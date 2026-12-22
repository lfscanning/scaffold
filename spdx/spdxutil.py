# Copyright The Linux Foundation
# SPDX-License-Identifier: Apache-2.0
import copy
import pdb
import urllib.error
import urllib.request
import uuid

# Utility class to support merging / fixing up SPDX documents

from license_expression import get_spdx_licensing, LicenseSymbol
from pathlib import Path
from spdx_python_model.bindings.v3_0_1 import JSONLDDeserializer, SHACLObjectSet, JSONLDSerializer
from spdx_tools.spdx.model.package import Package
from spdx_tools.spdx.model.package import ExternalPackageRef
from spdx_tools.spdx.model.package import ExternalPackageRefCategory
from spdx_tools.spdx.model.package import PackagePurpose
from spdx_tools.spdx.model.actor import Actor
from spdx_tools.spdx.model.annotation import Annotation
from spdx_tools.spdx.model.annotation import AnnotationType
from spdx_tools.spdx.model.actor import ActorType
from spdx_tools.spdx.model.relationship import Relationship
from spdx_tools.spdx.model.relationship import RelationshipType
from spdx_tools.spdx.model.extracted_licensing_info import ExtractedLicensingInfo
from spdx_tools.spdx.model import SpdxNoAssertion, Document
from spdx_tools.spdx.model import SpdxNone
from spdx_tools.spdx.parser.parse_anything import parse_file
from spdx_tools.spdx.writer.write_anything import write_file
from spdx_tools.common.spdx_licensing import spdx_licensing as tools_python_licensing
import spdx_tools.spdx.document_utils as document_utils
import spdx_tools.spdx.spdx_element_utils as spdx_element_utils
from spdx_python_model import v3_0_1 as spdx_3_0
from datatypes import ProjectRepoType
from slmjson import loadSLMCategories
import re
import os
import json

'''
updates the licensing parser for SPDX and adds back in missing symbols
for NONE, NOASSERTION and deprecated licenses
'''
def updateLicensing(licensing):
    licensing.known_symbols['NOASSERTION'] = LicenseSymbol('NOASSERTION')
    licensing.known_symbols['NONE'] = LicenseSymbol('NONE')
    licensing.known_symbols['AGPL-1.0'] = LicenseSymbol('AGPL-1.0')
    licensing.known_symbols['AGPL-3.0'] = LicenseSymbol('AGPL-3.0')
    licensing.known_symbols['BSD-2-Clause-FreeBSD'] = LicenseSymbol('BSD-2-Clause-FreeBSD')
    licensing.known_symbols['BSD-2-Clause-NetBSD'] = LicenseSymbol('BSD-2-Clause-NetBSD')
    licensing.known_symbols['bzip2-1.0.5'] = LicenseSymbol('bzip2-1.0.5')
    licensing.known_symbols['eCos-2.0'] = LicenseSymbol('eCos-2.0')
    licensing.known_symbols['GFDL-1.1'] = LicenseSymbol('GFDL-1.1')
    licensing.known_symbols['GFDL-1.2'] = LicenseSymbol('GFDL-1.2')
    licensing.known_symbols['GFDL-1.3'] = LicenseSymbol('GFDL-1.3')
    licensing.known_symbols['GPL-1.0'] = LicenseSymbol('GPL-1.0')
    licensing.known_symbols['GPL-1.0+'] = LicenseSymbol('GPL-1.0+')
    licensing.known_symbols['GPL-2.0'] = LicenseSymbol('GPL-2.0')
    licensing.known_symbols['GPL-2.0+'] = LicenseSymbol('GPL-2.0+')
    licensing.known_symbols['GPL-2.0-with-autoconf-exception'] = LicenseSymbol('GPL-2.0-with-autoconf-exception')
    licensing.known_symbols['GPL-2.0-with-bison-exception'] = LicenseSymbol('GPL-2.0-with-bison-exception')
    licensing.known_symbols['GPL-2.0-with-classpath-exception'] = LicenseSymbol('GPL-2.0-with-classpath-exception')
    licensing.known_symbols['GPL-2.0-with-font-exception'] = LicenseSymbol('GPL-2.0-with-font-exception')
    licensing.known_symbols['GPL-2.0-with-GCC-exception'] = LicenseSymbol('GPL-2.0-with-GCC-exception')
    licensing.known_symbols['GPL-3.0'] = LicenseSymbol('GPL-3.0')
    licensing.known_symbols['GPL-3.0+'] = LicenseSymbol('GPL-3.0+')
    licensing.known_symbols['GPL-3.0-with-autoconf-exception'] = LicenseSymbol('GPL-3.0-with-autoconf-exception')
    licensing.known_symbols['GPL-3.0-with-GCC-exception'] = LicenseSymbol('GPL-3.0-with-GCC-exception')
    licensing.known_symbols['LGPL-2.0'] = LicenseSymbol('LGPL-2.0')
    licensing.known_symbols['LGPL-2.0+'] = LicenseSymbol('LGPL-2.0+')
    licensing.known_symbols['LGPL-2.1'] = LicenseSymbol('LGPL-2.1')
    licensing.known_symbols['LGPL-2.1+'] = LicenseSymbol('LGPL-2.1+')
    licensing.known_symbols['LGPL-3.0'] = LicenseSymbol('LGPL-3.0')
    licensing.known_symbols['LGPL-3.0+'] = LicenseSymbol('LGPL-3.0+')
    licensing.known_symbols['Net-SNMP'] = LicenseSymbol('Net-SNMP')
    licensing.known_symbols['Nunit'] = LicenseSymbol('Nunit')
    licensing.known_symbols['StandardML-NJ'] = LicenseSymbol('StandardML-NJ')
    licensing.known_symbols['wxWindows'] = LicenseSymbol('wxWindows')


    licensing.known_symbols_lowercase['noassertion'] = LicenseSymbol('NOASSERTION')
    licensing.known_symbols_lowercase['none'] = LicenseSymbol('NONE')
    licensing.known_symbols_lowercase['agpl-1.0'] = LicenseSymbol('AGPL-1.0')
    licensing.known_symbols_lowercase['agpl-3.0'] = LicenseSymbol('AGPL-3.0')
    licensing.known_symbols_lowercase['bsd-2-clause-freebsd'] = LicenseSymbol('BSD-2-Clause-FreeBSD')
    licensing.known_symbols_lowercase['bsd-2-clause-netbsd'] = LicenseSymbol('BSD-2-Clause-NetBSD')
    licensing.known_symbols_lowercase['bzip2-1.0.5'] = LicenseSymbol('bzip2-1.0.5')
    licensing.known_symbols_lowercase['ecos-2.0'] = LicenseSymbol('eCos-2.0')
    licensing.known_symbols_lowercase['gfdl-1.1'] = LicenseSymbol('GFDL-1.1')
    licensing.known_symbols_lowercase['gfdl-1.2'] = LicenseSymbol('GFDL-1.2')
    licensing.known_symbols_lowercase['gfdl-1.3'] = LicenseSymbol('GFDL-1.3')
    licensing.known_symbols_lowercase['gpl-1.0'] = LicenseSymbol('GPL-1.0')
    licensing.known_symbols_lowercase['gpl-1.0+'] = LicenseSymbol('GPL-1.0+')
    licensing.known_symbols_lowercase['gpl-2.0'] = LicenseSymbol('GPL-2.0')
    licensing.known_symbols_lowercase['gpl-2.0+'] = LicenseSymbol('GPL-2.0+')
    licensing.known_symbols_lowercase['gpl-2.0-with-autoconf-exception'] = LicenseSymbol('GPL-2.0-with-autoconf-exception')
    licensing.known_symbols_lowercase['gpl-2.0-with-bison-exception'] = LicenseSymbol('GPL-2.0-with-bison-exception')
    licensing.known_symbols_lowercase['gpl-2.0-with-classpath-exception'] = LicenseSymbol('GPL-2.0-with-classpath-exception')
    licensing.known_symbols_lowercase['gpl-2.0-with-font-exception'] = LicenseSymbol('GPL-2.0-with-font-exception')
    licensing.known_symbols_lowercase['gpl-2.0-with-gcc-exception'] = LicenseSymbol('GPL-2.0-with-GCC-exception')
    licensing.known_symbols_lowercase['gpl-3.0'] = LicenseSymbol('GPL-3.0')
    licensing.known_symbols_lowercase['gpl-3.0+'] = LicenseSymbol('GPL-3.0+')
    licensing.known_symbols_lowercase['gpl-3.0-with-autoconf-exception'] = LicenseSymbol('GPL-3.0-with-autoconf-exception')
    licensing.known_symbols_lowercase['gpl-3.0-with-gcc-exception'] = LicenseSymbol('GPL-3.0-with-GCC-exception')
    licensing.known_symbols_lowercase['lgpl-2.0'] = LicenseSymbol('LGPL-2.0')
    licensing.known_symbols_lowercase['lgpl-2.0+'] = LicenseSymbol('LGPL-2.0+')
    licensing.known_symbols_lowercase['lgpl-2.1'] = LicenseSymbol('LGPL-2.1')
    licensing.known_symbols_lowercase['lgpl-2.1+'] = LicenseSymbol('LGPL-2.1+')
    licensing.known_symbols_lowercase['lgpl-3.0'] = LicenseSymbol('LGPL-3.0')
    licensing.known_symbols_lowercase['lgpl-3.0+'] = LicenseSymbol('LGPL-3.0+')
    licensing.known_symbols_lowercase['net-snmp'] = LicenseSymbol('Net-SNMP')
    licensing.known_symbols_lowercase['nunit'] = LicenseSymbol('Nunit')
    licensing.known_symbols_lowercase['standardml-nj'] = LicenseSymbol('StandardML-NJ')
    licensing.known_symbols_lowercase['wxwindows'] = LicenseSymbol('wxWindows')

'''
Gets the licensing parser for SPDX and adds back in missing symbols
for NONE, NOASSERTION and deprecated licenses
'''
def getLicensing():
    licensing = get_spdx_licensing()
    updateLicensing(licensing)
    return licensing

'''
Parses the SPDX JSON file for any license expressions that do not parse
Fix these license by converting them to an extracted license info
'''
def fixLicenseExpressions(fileName):
    with open(fileName, 'r', encoding='utf-8') as file:
        spdxJson = json.load(file)
    extractedLicenseText = {}
    licensing = getLicensing()
    _fix_license_expressions(spdxJson, extractedLicenseText, licensing)
    _replace_nossertion_in_expressions(spdxJson, extractedLicenseText, licensing)
    if extractedLicenseText:
        if 'hasExtractedLicensingInfos' in spdxJson:
            extracted = spdxJson['hasExtractedLicensingInfos']
        else:
            extracted = []
            spdxJson['hasExtractedLicensingInfos'] = extracted
        for lic in extractedLicenseText.values():
            extracted.append(lic)
    with open(fileName, 'w', encoding='utf-8') as file:
        json.dump(spdxJson, file)

def _replace_nossertion_in_expressions(elementJson, extractedLicenseText, licensing):
    if isinstance(elementJson, dict):
        found_no_assertion = False
        for key, value in elementJson.items():
            if key == "licenseConcluded" or key == "licenseDeclared":
                if len(licensing.license_symbols(value)) > 1 and "NOASSERTION" in value:
                    found_no_assertion = True
                    elementJson[key] = value.replace("NOASSERTION", "LicenseRef-NOASSERTION")
            else:
                _replace_nossertion_in_expressions(value, extractedLicenseText, licensing)
        if found_no_assertion and not "LicenseRef-NOASSERTION" in extractedLicenseText:
            extractedLicenseText["LicenseRef-NOASSERTION"] = {
                "licenseId": "LicenseRef-NOASSERTION",
                "extractedText": "This license represents a situation where a license for a component could not be found or concluded"
            }
    elif isinstance(elementJson, list):
        for value in elementJson:
            _replace_nossertion_in_expressions(value, extractedLicenseText, licensing)

def _fix_license_expressions(elementJson, extractedLicenseText, licensing):
    if isinstance(elementJson, dict):
        fixedLicenses = {}
        for key, value in elementJson.items():
            if key == "licenseConcluded" or key == "licenseDeclared":
                try:
                    for lic_symbol in licensing.license_symbols(value):
                        if str(lic_symbol).startswith("LicenseRef-"):
                            licensing.known_symbols[str(lic_symbol)] = lic_symbol
                    test = licensing.parse(value, validate=True, strict=True)
                except:
                    if not value in extractedLicenseText:
                        licenseId = 'LicenseRef-fixed-' + hex(abs(hash(value)))
                        extractedLicenseText[value] = {
                            "licenseId": licenseId,
                            "extractedText": value
                        }
                    else:
                        licenseId = extractedLicenseText[value]['licenseId']
                    fixedLicenses[key] = licenseId
            else:
                _fix_license_expressions(value, extractedLicenseText, licensing)
        for key, value in fixedLicenses.items():
            elementJson[key] = value
    elif isinstance(elementJson, list):
        for value in elementJson:
            _fix_license_expressions(value, extractedLicenseText, licensing)

'''
Parses an SPDX file with a supported file extension
Raises SPDXParsingError on parsing errors
'''
def parseFile(file):
    updateLicensing(tools_python_licensing)
    return parse_file(file)

'''
writes an SPDX document to a file in the format dictated by the file extension
'''
def writeFile(spdx_document, file):
    write_file(spdx_document, file, validate=False)
    print("SPDX successfully written")
    
def augmentTrivyDocument(spdx_document, cfg, prj, sp, build_errors):
    remove_dup_packages(spdx_document)
    licensing = getLicensing()
    license_text_cache = Path(cfg._zippath) / "license_text_cache"
    license_text_cache.mkdir(parents=True, exist_ok=True)
    # find the root of the document
    describes = None
    for relationship in spdx_document.relationships:
        if relationship.relationship_type == RelationshipType.DESCRIBES and relationship.spdx_element_id == 'SPDXRef-DOCUMENT' and \
                spdx_element_utils.get_element_type_from_spdx_id(relationship.related_spdx_element_id, spdx_document) == Package:
            describes = document_utils.get_element_from_spdx_id(spdx_document, relationship.related_spdx_element_id)
    if describes == None:
        print("No document describes, Trivy document not augmented")
        return False
    # Set the name to the "project.subproject"
    describes.name = prj._name + "." + sp._name
    # set the version to the date the analysis was run
    describes.version = cfg._month
    # Collect the project licenses and set the project license to the AND of all project licenses
    # if subproject policy name is an empty string, then use the first
    # policy if there is only one (if there's more than one, error out)
    if sp._slm_policy_name == "":
        if len(prj._slm_policies) == 1:
            policy = list(prj._slm_policies.values())[0]
        else:
            print(f"{prj._name}/{sp._name}: no slm policy specified for subproject but project has multiple policies, won't fix the Trivy SBOM")
            return False
    # otherwise get the right policy for this subproject, or fail if we can't
    else:
        try:
            policy = prj._slm_policies[sp._slm_policy_name]
        except KeyError:
            print(f"{prj._name}/{sp._name}: slm policy name \"{sp._slm_policy_name}\" not defined, won't fix the Trivy SBOM")
            return False
    subproject_licenses = []
    for category in policy._category_configs:
        if category._name == "Project Licenses":
            if len(category._license_configs) > 0:
                subproject_licenses.append(category._license_configs[0]._name)
    try:
        subprojectDeclaredLicense = licenseStringsToExpression(subproject_licenses, spdx_document.extracted_licensing_info, licensing, license_text_cache)
    except:
        print(f'Error converting license IDs to expressions for {subproject_licenses}.  Fix the config file to contain accurate SPDX license IDs')
        return False
    # Create the concluded license with the AND of all the found licenses from FOSSOlogy
    reportFolder = os.path.join(cfg._storepath, cfg._month, "report", prj._name)
    jsonFilename = f"{sp._name}-{sp._code_pulled}.json"
    jsonPath = os.path.join(reportFolder, jsonFilename)
    if os.path.exists(jsonPath):
        # load JSON license scan results
        categories = loadSLMCategories(prj, sp, jsonPath)
        subprojectConcludedLicenses = []
        for cat in categories:
            # skip category if it has no files
            if cat._numfiles > 0:
                for lic in cat._licenses:
                    if lic._numfiles > 0:
                        subprojectConcludedLicenses.append(lic._name)
        for lic in subproject_licenses:
            if not lic in subprojectConcludedLicenses:
                subprojectConcludedLicenses.append(lic)
        subprojectConcludedLicense = licenseStringsToExpression(subprojectConcludedLicenses, spdx_document.extracted_licensing_info, licensing, license_text_cache)
    else:
        print(f"{prj._name}/{sp._name}: No SLM JSON file found - using project declared license as concluded license")
        subprojectConcludedLicense = subprojectDeclaredLicense
    
    describes.license_declared = subprojectDeclaredLicense
    describes.license_concluded = subprojectConcludedLicense
    describes.supplier = Actor(actor_type = ActorType.ORGANIZATION, name = 'Linux Foundation Project ' + prj._name)
    
    # Add a level under root for each of the repos
    repo_packages = {}
    for repo in sp._code_repos.keys():
        name = repo
        fileAnalyzed = False
        gerrit = sp._repotype == ProjectRepoType.GERRIT
        if sp._repotype == ProjectRepoType.GITHUB:
            locator = 'pkg:github/' + sp._github_org + '/' + repo + '@' + sp._code_repos[repo]
            purl = ExternalPackageRef(category=ExternalPackageRefCategory.PACKAGE_MANAGER, reference_type='purl', locator=locator)
            # https://github.com/lfscanning/scaffold/archive/7ef25b63f44cb3a68cd60a3c26532e13853917a2.zip
            download_location = 'https://github.com/' + sp._github_org + '/' + repo + '/archive/' + sp._code_repos[repo] + '.zip'
            external_references = [purl]
        elif sp._repotype == ProjectRepoType.GITHUB_SHARED:
            locator = 'pkg:github/' + prj._github_shared_org + '/' + repo + '@' + sp._code_repos[repo]
            purl = ExternalPackageRef(category=ExternalPackageRefCategory.PACKAGE_MANAGER, reference_type='purl', locator=locator)
            # https://github.com/lfscanning/scaffold/archive/7ef25b63f44cb3a68cd60a3c26532e13853917a2.zip
            download_location = 'https://github.com/' + prj._github_shared_org + '/' + repo + '/archive/' + sp._code_repos[repo] + '.zip'
            external_references = [purl]
        # elif gerrit:
            # https://gerrit.onap.org/r/aai/aai-common
            # git clone "https://gerrit.onap.org/r/aai"
        else:
            download_location = SpdxNoAssertion()
            external_references = []
        version = sp._code_repos[repo]
        if not version:
            print(f"{prj._name}/{sp._name}: Version is empty for the package augmentation")
        spdx_id = toSpdxRef(prj._name + "-" + sp._name + '-' + repo)
        supplier = Actor(actor_type = ActorType.ORGANIZATION, name = 'Linux Foundation Project ' + prj._name)
        source_info = 'The source this package was part of the LF Scanning configuration for the project ' + prj._name
        comment = 'This package was added to the Trivy analysis for the ' + name + ' by the Scaffold tool SBOM augmentation'
        repo_packages[repo] = Package(spdx_id = spdx_id, name = repo.replace("/", "-"), download_location = download_location, version = version, supplier = supplier, \
                                        files_analyzed = False, source_info = source_info, license_concluded = subprojectConcludedLicense, \
                                        license_declared = subprojectDeclaredLicense, comment = comment, external_references = external_references, \
                                        primary_package_purpose = PackagePurpose.SOURCE)
        spdx_document.packages.append(repo_packages[repo])
        # add a contains relationship from the root to this package
        spdx_document.relationships.append(Relationship(spdx_element_id=describes.spdx_id, relationship_type=RelationshipType.CONTAINS, related_spdx_element_id=spdx_id))
    # move all the existing described relationships to their appropriate described fields
    for relationship in spdx_document.relationships:
        if relationship.spdx_element_id == describes.spdx_id:
            related_element = document_utils.get_element_from_spdx_id(spdx_document, relationship.related_spdx_element_id)
            repo = findRepoName(related_element, sp._repos)
            if repo:
                relationship.spdx_element_id = repo_packages[repo].spdx_id

    # Add version and supplier info for any Trivy generated packages representing metadata files
    for pkg in spdx_document.packages:
        m = re.match(r'([^/]+)/.+', pkg.name)
        if m and m.group(1) in repo_packages:
            repo_pkg = repo_packages[m.group(1)]
            if not hasattr(pkg, 'version') or not pkg.version:
                pkg.version = repo_pkg.version
            if not hasattr(pkg, 'supplier') or not pkg.supplier:
                pkg.supplier = repo_pkg.supplier
                
    # Fix up the creation info to add scaffold and Parlay as a tool and Linux Foundation as an organization
    spdx_document.creation_info.creators.append(Actor(actor_type = ActorType.ORGANIZATION, name = 'Linux Foundation'))
    spdx_document.creation_info.creators.append(Actor(actor_type = ActorType.TOOL, name = 'Scaffold'))
    spdx_document.creation_info.creators.append(Actor(actor_type = ActorType.TOOL, name = 'Parlay'))
    for spdx_element in spdx_document.packages:
        spdx_element.license_concluded = fix_license(spdx_element.license_concluded, spdx_document.extracted_licensing_info, licensing, license_text_cache)
        if spdx_element.license_declared == SpdxNone() or spdx_element.license_declared == SpdxNoAssertion():
            spdx_element.license_declared = spdx_element.license_concluded
        else:
            spdx_element.license_declared = fix_license(spdx_element.license_declared, spdx_document.extracted_licensing_info, licensing, license_text_cache)
        fix_download_location(spdx_element)
        fix_attribution_text(spdx_element, spdx_document.annotations, spdx_document.creation_info.created)
    # Change the NONES to NOASSERTION for licenses and download locations
    # Change any license IDs in expressions to LicenseRef's
    # Change attribution text to annotations
    for spdx_element in spdx_document.files:
        spdx_element.license_concluded = fix_license(spdx_element.license_concluded, spdx_document.extracted_licensing_info, licensing, license_text_cache)
        if not hasattr(spdx_element, 'license_declared') or spdx_element.license_declared == SpdxNone() or spdx_element.license_declared == SpdxNoAssertion():
            spdx_element.license_declared = spdx_element.license_concluded
        else:
            spdx_element.license_declared = fix_license(spdx_element.license_declared, spdx_document.extracted_licensing_info, licensing, license_text_cache)
        fix_download_location(spdx_element)
        fix_attribution_text(spdx_element, spdx_document.annotations, spdx_document.creation_info.created)
    for spdx_element in spdx_document.snippets:
        spdx_element.license_concluded = fix_license(spdx_element.license_concluded, spdx_document.extracted_licensing_info, licensing, license_text_cache)
        if not hasattr(spdx_element, 'license_declared') or spdx_element.license_declared == SpdxNone() or spdx_element.license_declared == SpdxNoAssertion():
            spdx_element.license_declared = spdx_element.license_concluded
        else:
            spdx_element.license_declared = fix_license(spdx_element.license_declared, spdx_document.extracted_licensing_info, licensing, license_text_cache)
        fix_download_location(spdx_element)
        fix_attribution_text(spdx_element, spdx_document.annotations, spdx_document.creation_info.created)
    # add any "known unknown" dependencies based on the build errors
    for error in build_errors["errors"]:
        error_repo_name, _, error_file = error["file"].partition("/")
        if error_repo_name in repo_packages.keys():
            rel = Relationship(spdx_element_id=repo_packages[error_repo_name].spdx_id,
                               relationship_type=RelationshipType.DEPENDS_ON,
                               related_spdx_element_id="NOASSERTION",
                               comment=f"The metadata file {error_file} could not be processed - any dependencies are missing from this package")
            spdx_document.relationships.append(rel)
    print("Trivy document augmented")
    return True
    
def remove_dup_packages(spdx_document):
    # Removes duplicate packages from the SPDX document which will cause validation to fail
    new_pkgs = [] # Note: we don't use the remove method on the spdx_document.packages due to performance issues
    all_pkg_ids = set(())
    num_dups = 0
    for pkg in spdx_document.packages:
        if pkg.spdx_id in all_pkg_ids:
            num_dups = num_dups + 1
        else:
            new_pkgs.append(pkg)
            all_pkg_ids.add(pkg.spdx_id)
    if num_dups > 0:
        print(f'Removing {num_dups} duplicate packages')
        spdx_document.packages = new_pkgs

def fix_license(lic, extracted_licensing_info, licensing, license_text_cache):
    if lic == SpdxNone():
        return SpdxNoAssertion()
    elif lic == SpdxNoAssertion():
        return lic
    else:
        unknown_keys = licensing.unknown_license_keys(lic)
        unparsed_lic = str(lic)
        for unknown_key in unknown_keys:
            # see if the unknown key is part of a WITH statement - we must replace these first
            # so that the second search for the pattern will just find the individual occurences
            withs = re.findall(f'([^ ]+) WITH ({re.escape(unknown_key)})', unparsed_lic)
            for w in withs:
                with_extracted_id = re.sub(r'[^0-9a-zA-Z\.\-]+', '-', w[0]) + '-LicenseRef-' + re.sub(r'[^0-9a-zA-Z\.\-\+]+', '-', w[1])
                if not with_extracted_id.startswith('LicenseRef-'):
                    with_extracted_id = 'LicenseRef-' + with_extracted_id
                with_id_found = False
                for existing in extracted_licensing_info:
                    if existing.license_id.lower() == with_extracted_id.lower():
                        with_id_found = True
                        with_extracted_id = existing.license_id # preserve the original case
                        break
                if not with_id_found:
                    extracted_licensing_info.append(ExtractedLicensingInfo(license_id = with_extracted_id, extracted_text = f'{w[0]} WITH {w[1]}', \
                                    comment = 'This license text represents a WITH statement found in licensing metadata - the actual text is not known'))
                unparsed_lic = re.sub(f'{re.escape(w[0])} WITH {re.escape(w[1])}', with_extracted_id, unparsed_lic)
            # Now we can handle the IDs not found in the WITH statements
            if unknown_key.startswith('LicenseRef-'):
                extracted_id = unknown_key
            else:
                extracted_id = 'LicenseRef-' + re.sub(r'[^0-9a-zA-Z\.\-]+', '-', unknown_key)
            found_id = in_extracted_licenses(extracted_id, extracted_licensing_info)
            if found_id:
                extracted_id = found_id # preserve the original case
            else:
                extracted_licensing_info.append(ExtractedLicensingInfo(license_id = extracted_id, extracted_text = unknown_key, \
                                    comment = 'This license text represents a string found in licensing metadata - the actual text is not known'))
            unparsed_lic = re.sub(r'(?<!LicenseRef-)' + re.escape(unknown_key), extracted_id, unparsed_lic)
        scancode_licenses = withs = re.findall(r"(?<![A-Za-z0-9.-])LicenseRef-scancode-[A-Za-z0-9.-]+", unparsed_lic)
        for scl in scancode_licenses:
            if not in_extracted_licenses(scl, extracted_licensing_info):
                extracted_licensing_info.append(ExtractedLicensingInfo(license_id = scl, extracted_text = getScancodeLicenseText(scl, license_text_cache)))
        return licensing.parse(unparsed_lic)

def in_extracted_licenses(license_id, extracted_licensing_info):
    # returns the extracted license ID with the proper case if the license_id is found in extracted_licensing_info
    # returns None if not found
    for existing in extracted_licensing_info:
        if existing.license_id.lower() == license_id.lower():
            return existing.license_id # preserve the original case
    return None  # not found

def fix_download_location(spdx_element):
    if not hasattr(spdx_element, 'download_location') or spdx_element.download_location == SpdxNone():
        spdx_element.download_location = SpdxNoAssertion()
        
def fix_attribution_text(spdx_element, annotations, date):
    if hasattr(spdx_element, 'attribution_texts'):
        for attribution in spdx_element.attribution_texts:
            annotations.append(Annotation(spdx_id = spdx_element.spdx_id, annotation_type = AnnotationType.OTHER, \
                                annotator = Actor(actor_type = ActorType.TOOL, name='Trivy'), annotation_date = date, \
                                annotation_comment = attribution))
    spdx_element.attribution_texts = []
    
def toSpdxRef(identifier):
    return 'SPDXRef-' + re.sub(r'[^0-9a-zA-Z\.\-\+]+', '-', identifier)
    
def findRepoName(element, repos):
    if element == None:
        return None
    for repo in repos:
        if element.name.startswith(f"{repo.replace('/','-')}/"):
            return repo
        if hasattr(element, 'source_info') and hasattr(element.source_info, 'startswith') and element.source_info.startswith(f"package found in: {repo.replace('/','-')}/"):
            return repo
    return None

def licenseStringsToExpression(license_strings, extracted_licensing_info, licensing, license_text_cache):
    if license_strings:
        licstr = _licenseStringToExpression(license_strings[0], extracted_licensing_info, licensing, license_text_cache)
        for i in range(1, len(license_strings)-1):
            licstr = licstr + " AND " + _licenseStringToExpression(license_strings[i], extracted_licensing_info, licensing, license_text_cache)
        return licensing.parse(licstr)
    else:
        return SpdxNoAssertion()
        
def _licenseStringToExpression(license_string, extracted_licensing_info, licensing, license_text_cache):
    try:
        lic = licensing.parse(license_string)
        if ' ' in license_string:
            return '(' + str(fix_license(lic, extracted_licensing_info, licensing, license_text_cache)) + ')'
        else:
            return str(fix_license(lic, extracted_licensing_info, licensing, license_text_cache))
    except:
        extracted_id = re.sub(r'[^0-9a-zA-Z\.\-]+', '-', license_string)
        if not extracted_id.startswith("LicenseRef-"):
            extracted_id = "LicenseRef-" + extracted_id
        extracted_id_found = False
        for existing in extracted_licensing_info:
            if existing.license_id == extracted_id:
                extracted_id_found = True
                break
        if not extracted_id_found:
            extracted_licensing_info.append(ExtractedLicensingInfo(license_id = extracted_id, extracted_text = license_string, \
                                comment = 'This license text represents a string found in licensing metadata - the actual text is not known'))
        return extracted_id
            
def mergeSpdxDocs(fossology_sbom, dependency_sbom, cfg, prj, sp):
    result = copy.deepcopy(dependency_sbom)
    # NOTE: We are assuming there are no conflicts between SPDX IDs in the two SBOMs due to the way they are generated
    added_file_spdxids = set()
    _addFossologyCreationInfo(result, fossology_sbom, prj, sp, cfg._month)
    _addFossologyExtractedLicenses(result, fossology_sbom)
    root = None
    for relationship in result.relationships:
        if relationship.relationship_type == RelationshipType.DESCRIBES and relationship.spdx_element_id == 'SPDXRef-DOCUMENT':
            root = document_utils.get_element_from_spdx_id(result, relationship.related_spdx_element_id)
    if not root:
        return result
    projectName = root.name
    for relationship in dependency_sbom.relationships:
        if relationship.relationship_type == RelationshipType.CONTAINS and relationship.spdx_element_id == root.spdx_id:
            # Top level repository names
            _copyRepoFromFossology(result, fossology_sbom, relationship.related_spdx_element_id[9+len(projectName):], added_file_spdxids)
    return result

def _addFossologyCreationInfo(sbom, fossology_sbom, prj, sp, date):
    sbom.creation_info.document_namespace = f"https://github.com/lfscanning/spdx-{prj._name}/{sp._name}/{date}/{prj._name}-{sp._name}-full/{str(uuid.uuid4())}"
    for creator in fossology_sbom.creation_info.creators:
        sbom.creation_info.creators.append(creator)

def _addFossologyExtractedLicenses(sbom, fossology_sbom):
    for extracedlicense in fossology_sbom.extracted_licensing_info:
        sbom.extracted_licensing_info.append(extracedlicense)

def _copyRepoFromFossology(sbom, fossology_sbom, repo_name, added_file_spdxids):
    repoPackage = None
    for pkg in sbom.packages:
        if re.fullmatch(f"SPDXRef-.+{repo_name}$", pkg.spdx_id):
            repoPackage = pkg
            break
    assert repoPackage, f"No repository package found for {repo_name}"
    repoPackage.files_analyzed = True
    for file in fossology_sbom.files:
        if re.fullmatch(f"^[^/]+/{repo_name}/.+", file.name):
            if not file.spdx_id in added_file_spdxids:
                sbom.files.append(file)
                added_file_spdxids.add(file.spdx_id)
            else:
                print(f"warning: already added fossology file ID {file.spdx_id}")
            sbom.relationships.append(Relationship(repoPackage.spdx_id, RelationshipType.CONTAINS, file.spdx_id))

def replaceInvalidLicenseWithExpression(jsonSpdx):
    elementsToAdd = []
    idIndex = 1
    for element in jsonSpdx["@graph"]:
        if element.get("type") == "Relationship":
            tos = element.get("to")
            for i in range(0, len(tos)):
                to = tos[i]
                if isinstance(to, dict) and to.get("type") == "simplelicensing_InvalidLicenseExpression":
                    # replace with a simple expressions
                    newElementId = element["spdxId"] + "_added_lic_" + str(idIndex)
                    idIndex = idIndex + 1
                    newElement = {
                        "type" : "simplelicensing_LicenseExpression",
                        "comment" : to.get("simplelicensing_SimpleLicensing.invalidLicenseMessage"),
                        "spdxId" : newElementId,
                        "creationInfo" : element.get("creationInfo"),
                        "simplelicensing_licenseExpression" : to.get("simplelicensing_licenseExpression")
                    }
                    elementsToAdd.append(newElement)
                    tos[i] = newElementId
        elif element.get("type") == "simplelicensing_InvalidLicenseExpression":
            # replace with a simple expressions
            element["type"] = "simplelicensing_LicenseExpression"
            element["comment"] = element["simplelicensing_SimpleLicensing_invalidLicenseMessage"]
            del element["simplelicensing_SimpleLicensing_invalidLicenseMessage"]
    for elementToAdd in elementsToAdd:
        jsonSpdx["@graph"].append(elementToAdd)

def fixSpdxV3File(spdxV3File):
    with open(spdxV3File, 'r') as file:
        jsonSpdx = json.load(file)
    replaceInvalidLicenseWithExpression(jsonSpdx)
    objectset = SHACLObjectSet()
    JSONLDDeserializer().deserialize_data(jsonSpdx, objectset)
    for doc in objectset.foreach_type("SpdxDocument"):
        doc_id = doc.spdxId
        i = doc_id.rfind("#")
        if i < 0:
            i = doc_id.rfind("/")
        if i < 0:
            i = len(doc_id)
        id_prefix = doc_id[0:i+1]
        # Insert SBOM between document and package
        found_sbom = False
        last_root = None
        for rootElement in doc.rootElement:
            if rootElement in objectset.foreach_type("software_Sbom"):
                found_sbom = True
                break
            last_root = rootElement
        if not found_sbom and last_root:
            sbom = spdx_3_0.software_Sbom()
            sbom.spdxId = id_prefix + "sbom"
            sbom.rootElement = [last_root]
            for element in doc.element:
                sbom.element.append(element)
            sbom.element.append(last_root)
            sbom.software_sbomType.append(spdx_3_0.software_SbomType.source)
            sbom.creationInfo = doc.creationInfo
            # remove the old root element - rootELement.remove does not seem to work, so we'll create a new array
            new_roots = []
            for rootElement in doc.rootElement:
                if rootElement != last_root:
                    new_roots.append(rootElement)
            new_roots.append(sbom)
            doc.rootElement = new_roots
        # Remove the describes relationship
        describes_relationships = []
        for relationship in objectset.foreach_type("Relationship"):
            if relationship.relationshipType == spdx_3_0.RelationshipType.describes:
                describes_relationships.append(relationship)
        for relationship in describes_relationships:
            objectset.objects.remove(relationship)
    # write back the file
    with open(spdxV3File, 'wb') as spdxfile:
        JSONLDSerializer().write(objectset, spdxfile)
    # pretty print
    json_data = None
    with open(spdxV3File, 'r') as spdxfile:
        json_data = json.load(spdxfile)
    with open(spdxV3File, 'w') as spdxfile:
        json.dump(json_data, spdxfile, indent=4)

def fixSpdxTagValue(sourceFilePath, destFilePath):
    try:
        with open(sourceFilePath, 'r') as source:
            try:
                with open(destFilePath, 'w') as dest:
                    for line in source:
                        if 'LicenseRef-' in line:
                            line = _fixLicenseRefs(line)
                        dest.write(line)
            except FileNotFoundError:
                print(f"Unable to create fixed SPDX file at {destFilePath} - directory does not exist")
                return False
            except PermissionError:
                print(f"Unable to create fixed SPDX file at {destFilePath} - permissions violation")
                return False
    except FileNotFoundError:
        print(f"SPDX tag-value file not found at {sourceFilePath}")
        return False
    return True

def _fixLicenseRefs(line):
    for refIter in re.finditer(r"(^|\s|>)(LicenseRef-(.+?))($|\s|<)", line):
        ref = refIter.group(2)
        fixedRef = re.sub(r'[^0-9a-zA-Z\.\-]+', '-', ref)
        if fixedRef != ref:
            line = re.sub(re.escape(ref), fixedRef, line)
    return line

def getScancodeLicenseText(licenseKey: str, cacheDir: Path) -> str:
    """Return cached license text, fetching from LicenseDB if missing."""
    cleanKey = licenseKey.removeprefix("LicenseRef-scancode-").strip()
    cacheFile = cacheDir / f"{cleanKey}.LICENSE"
    if cacheFile.exists():
        return cacheFile.read_text(encoding="utf-8")

    url = f"https://scancode-licensedb.aboutcode.org/{cleanKey}.LICENSE"
    req = urllib.request.Request(
        url, headers={"User-Agent": "Python-LicenseDB-Client"}
    )

    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            text = response.read().decode("utf-8")
            if not text:
                text = f"The scancode license {cleanKey} does not have any associated text"
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return f"License text for {licenseKey} not found at https://aboutcode.org/"
    except Exception as e:
        return f"WARNING: Unable to retrieve license text for '{licenseKey}': {e}"
    # Write atomically via a temporary file to prevent partial reads
    tmpFile = cacheFile.with_suffix(".tmp")
    tmpFile.write_text(text, encoding="utf-8")
    tmpFile.replace(cacheFile)
    return text
