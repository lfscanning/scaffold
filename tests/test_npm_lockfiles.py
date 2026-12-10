# SPDX-FileCopyrightText: Copyright The Linux Foundation
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

import json
import os
import tempfile
import unittest

import npm_lockfiles


def write(base, rel, content="{}"):
    path = os.path.join(base, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content if isinstance(content, str) else json.dumps(content))


class FindProjectsTest(unittest.TestCase):
    def find(self, base):
        skipped = []
        dirs = npm_lockfiles.find_npm_projects_without_lockfile(base, log=lambda m: None, skipped=skipped)
        # Compare with '/' separators on every platform (os.path.relpath uses '\\' on Windows).
        return sorted(os.path.relpath(d, base).replace(os.sep, "/") for d in dirs), skipped

    def test_project_with_own_lockfile_is_left_out(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "app/package.json")
            write(d, "app/package-lock.json")
            self.assertEqual(self.find(d)[0], [])

    def test_npm_workspace_members_covered_but_independent_subproject_is_not(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "package.json", {"workspaces": ["packages/*"]})
            write(d, "package-lock.json")
            write(d, "packages/member/package.json")
            write(d, "tools/standalone/package.json")  # not a member: has its own dependencies
            self.assertEqual(self.find(d)[0], ["tools/standalone"])

    def test_workspaces_object_form_and_exclusion(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "package.json", {"workspaces": {"packages": ["packages/*", "!packages/legacy"]}})
            write(d, "package-lock.json")
            write(d, "packages/new/package.json")
            write(d, "packages/legacy/package.json")
            self.assertEqual(self.find(d)[0], ["packages/legacy"])

    def test_member_listed_in_package_lock_is_covered_without_globs(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "package.json", {})
            write(d, "package-lock.json", {"packages": {"": {}, "examples/demo": {}, "node_modules/a": {}}})
            write(d, "examples/demo/package.json")
            write(d, "examples/other/package.json")
            self.assertEqual(self.find(d)[0], ["examples/other"])

    def test_double_star_glob(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "package.json", {"workspaces": ["apps/**"]})
            write(d, "yarn.lock", "")
            write(d, "apps/a/b/package.json")
            self.assertEqual(self.find(d)[0], [])

    def test_pnpm_workspace(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "pnpm-workspace.yaml", "packages:\n  - 'apps/*'\n  - '!apps/legacy'\n")
            write(d, "pnpm-lock.yaml", "")
            write(d, "apps/web/package.json")
            write(d, "apps/legacy/package.json")
            write(d, "other/x/package.json")
            self.assertEqual(self.find(d)[0], ["apps/legacy", "other/x"])

    def test_pnpm_inline_list(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "pnpm-workspace.yaml", "packages: ['a', 'b/*']\n")
            write(d, "pnpm-lock.yaml", "")
            write(d, "a/package.json")
            write(d, "b/c/package.json")
            write(d, "d/package.json")
            self.assertEqual(self.find(d)[0], ["d"])

    def test_lockfile_without_workspaces_does_not_cover_subprojects(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "package.json", {"name": "root"})
            write(d, "package-lock.json", {"packages": {"": {}}})
            write(d, "vendor/lib/package.json")
            self.assertEqual(self.find(d)[0], ["vendor/lib"])

    def test_nested_member_of_a_middle_directory_workspace(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "package.json", {"workspaces": ["services/*"]})
            write(d, "package-lock.json")
            write(d, "services/api/package.json", {"workspaces": ["libs/*"]})
            write(d, "services/api/package-lock.json")
            write(d, "services/api/libs/util/package.json")
            self.assertEqual(self.find(d)[0], [])

    def test_unsupported_protocol_project_is_reported_as_skipped(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "ws/package.json", '{"dependencies": {"a": "workspace:*"}}')
            dirs, skipped = self.find(d)
            self.assertEqual(dirs, [])
            self.assertEqual([s["file"] for s in skipped], [os.path.join("ws", "package.json")])


if __name__ == "__main__":
    unittest.main()
