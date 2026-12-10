# SPDX-FileCopyrightText: Copyright The Linux Foundation
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

import fnmatch
import json
import os
import re
from subprocess import run, PIPE

# If any of these exist in a project's directory, the project is already locked and npm doesn't need to
# generate anything. A lock file in a parent directory only counts if the project is a workspace member of
# that parent (see _is_workspace_member): otherwise it is an independent project with its own dependencies.
# Trivy reads all of these formats.
NPM_LOCKFILES = ("package-lock.json", "npm-shrinkwrap.json")
OTHER_LOCKFILES = ("yarn.lock", "pnpm-lock.yaml", "bun.lock", "bun.lockb")
ALL_LOCKFILES = NPM_LOCKFILES + OTHER_LOCKFILES

# Yarn and pnpm dependency syntax that npm cannot resolve (npm fails with 'Unsupported URL Type "workspace:"')
UNSUPPORTED_NPM_PROTOCOLS = ('"workspace:', '"catalog:')


def _glob_match(pattern, rel_path):
    """Match a workspace glob such as 'packages/*' or 'apps/**' against a '/'-separated relative path."""
    pat = [s for s in pattern.strip().strip("/").split("/") if s not in ("", ".")]
    parts = rel_path.split("/")

    def match(i, j):
        if i == len(pat):
            return j == len(parts)
        if pat[i] == "**":
            return any(match(i + 1, k) for k in range(j, len(parts) + 1))
        return j < len(parts) and fnmatch.fnmatchcase(parts[j], pat[i]) and match(i + 1, j + 1)

    return match(0, 0)


def _pnpm_workspace_globs(path):
    """The 'packages:' list of a pnpm-workspace.yaml (simple parser: block list or inline [a, b] list)."""
    try:
        with open(path, 'r', encoding='utf-8', errors='replace') as f:
            lines = f.read().splitlines()
    except OSError:
        return []
    globs = []
    in_packages = False
    for line in lines:
        line = line.split(" #")[0].rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r"^packages\s*:\s*(.*)$", line)
        if m:
            in_packages = True
            inline = m.group(1).strip()
            if inline.startswith("["):
                globs += [g.strip().strip("'\"") for g in inline.strip("[]").split(",") if g.strip()]
                in_packages = False
            continue
        if in_packages:
            item = re.match(r"^\s*-\s*(.+)$", line)
            if item:
                globs.append(item.group(1).strip().strip("'\""))
            elif not line[0].isspace():
                in_packages = False
    return globs


def _workspace_info(root):
    """
    What the workspace root `root` says about its members, as (lock_paths, globs):
      lock_paths  project paths listed in its package-lock.json / npm-shrinkwrap.json (None if there is none)
      globs       workspace globs from package.json "workspaces" and pnpm-workspace.yaml
    """
    lock_paths = None
    for name in NPM_LOCKFILES:
        path = os.path.join(root, name)
        if os.path.isfile(path):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    packages = json.load(f).get("packages")
            except (OSError, ValueError, AttributeError):
                continue
            if isinstance(packages, dict):
                lock_paths = {k for k in packages if k and "node_modules" not in k.split("/")}
                break

    globs = []
    try:
        with open(os.path.join(root, 'package.json'), 'r', encoding='utf-8', errors='replace') as f:
            workspaces = json.load(f).get("workspaces")
        if isinstance(workspaces, dict):
            workspaces = workspaces.get("packages")
        if isinstance(workspaces, list):
            globs += [g for g in workspaces if isinstance(g, str)]
    except (OSError, ValueError, AttributeError):
        pass
    globs += _pnpm_workspace_globs(os.path.join(root, 'pnpm-workspace.yaml'))
    return lock_paths, globs


def _is_workspace_member(root, directory, cache):
    """True if `directory` is a workspace member of `root`, so root's lock file covers its dependencies."""
    if root not in cache:
        cache[root] = _workspace_info(root)
    lock_paths, globs = cache[root]
    rel = os.path.relpath(directory, root).replace(os.sep, "/")
    if lock_paths and rel in lock_paths:
        return True
    includes = [g for g in globs if not g.startswith("!")]
    excludes = [g[1:] for g in globs if g.startswith("!")]
    return any(_glob_match(g, rel) for g in includes) and not any(_glob_match(g, rel) for g in excludes)


def _is_locked(directory, source_dir, locked_dirs, cache):
    """
    True if the project in `directory` is already covered by a lock file: one in the directory itself, or one in
    a parent directory (up to source_dir) of which the project is a workspace member. A lock file in a parent
    that doesn't list the project as a member doesn't cover it.
    """
    source_dir = os.path.normpath(source_dir)
    directory = os.path.normpath(directory)
    if directory in locked_dirs:
        return True
    current = directory
    while current != source_dir:
        parent = os.path.dirname(current)
        if parent == current:  # reached the filesystem root
            break
        current = parent
        if current in locked_dirs and _is_workspace_member(current, directory, cache):
            return True
    return False


def _uses_unsupported_protocol(package_json_path):
    try:
        with open(package_json_path, 'r', encoding='utf-8', errors='replace') as f:
            content = f.read()
    except OSError:
        return False
    return any(protocol in content for protocol in UNSUPPORTED_NPM_PROTOCOLS)


def _record_skip(skipped, source_dir, package_json, reason):
    if skipped is not None:
        skipped.append({
            "ecosystem": "npm",
            "file": os.path.relpath(package_json, source_dir),
            "reason": reason,
        })


def find_npm_projects_without_lockfile(source_dir, log=print, skipped=None):
    """
    Return directories containing a package.json that npm can lock and that have no lock file.
    A project is left out if a lock file exists in its directory, or in a parent directory of which it is a
    workspace member (listed in the parent's lock file or matching its "workspaces" / pnpm-workspace.yaml
    globs); that is not reported. A project under a locked parent that does not list it as a member is an
    independent project and is included.
    A project is also left out if it uses Yarn/pnpm-only dependency syntax such as "workspace:*"
    that npm can't process; that is reported as skipped.

    If `skipped` is a list, one dict is appended to it for each project skipped for that reason:
        {"ecosystem": "npm", "file": <package.json path relative to source_dir>, "reason": <why>}
    """
    npm_dirs = []
    locked_dirs = set()
    workspace_cache = {}
    for (root, dirs, files) in os.walk(source_dir, topdown=True):
        if any(lockfile in files for lockfile in ALL_LOCKFILES):
            locked_dirs.add(os.path.normpath(root))
        if 'package.json' in files \
                and 'node_modules/' not in root \
                and 'node_modules' not in dirs:
            package_json = os.path.join(root, 'package.json')
            if _is_locked(root, source_dir, locked_dirs, workspace_cache):
                pass  # already locked: nothing to do, and not reported as skipped
            elif _uses_unsupported_protocol(package_json):
                _record_skip(skipped, source_dir, package_json,
                             "package.json uses Yarn/pnpm workspace syntax that npm can't resolve "
                             "and no Yarn/pnpm lock file was found")
            else:
                npm_dirs.append(root)
        if 'node_modules' in dirs:
            dirs.remove('node_modules')
        if '.git' in dirs:
            dirs.remove('.git')
    return npm_dirs


def generate_npm_lockfiles(source_dir, npm_exe, cache_dir, log=print, errors=None, skipped=None):
    """
    Create package-lock.json for NPM projects that don't have a lock file so that Trivy can
    see their resolved dependencies. Only the lock file is produced: nothing is installed into
    node_modules and no package scripts are run. Failures never stop the run. Nothing is logged
    for individual projects: failures and skips are collected in `errors` and `skipped`.

    If `errors` is a list, one dict is appended to it for each failure:
        {"ecosystem": "npm", "file": <package.json path relative to source_dir>, "error": <message>}
    If `skipped` is a list, one dict is appended to it for each skipped project:
        {"ecosystem": "npm", "file": <package.json path relative to source_dir>, "reason": <why>}

    Returns {"processed": <projects npm was run for>, "failed": <how many of those failed>}.
    """
    failed = 0
    processed = 0
    for npm_dir in find_npm_projects_without_lockfile(source_dir, log=log, skipped=skipped):
        processed += 1
        cmd = [npm_exe, "install",
               "--package-lock-only",
               "--ignore-scripts",
               "--omit=dev",
               "--no-audit",
               "--no-fund",
               "--cache", cache_dir]
        cp = run(cmd, stdout=PIPE, stderr=PIPE, universal_newlines=True, cwd=npm_dir)
        metadata_file = os.path.relpath(os.path.join(npm_dir, "package.json"), source_dir)
        if cp.returncode != 0:
            failed += 1
            if errors is not None:
                errors.append({
                    "ecosystem": "npm",
                    "file": metadata_file,
                    "error": (cp.stderr or cp.stdout or "").strip() or f"npm exited with code {cp.returncode}",
                })
        elif not any(os.path.exists(os.path.join(npm_dir, name)) for name in NPM_LOCKFILES):
            failed += 1
            if errors is not None:
                errors.append({
                    "ecosystem": "npm",
                    "file": metadata_file,
                    "error": "npm succeeded but produced no lock file",
                })
    return {"processed": processed, "failed": failed}
