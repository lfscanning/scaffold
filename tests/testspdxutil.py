# Copyright The Linux Foundation
# SPDX-License-Identifier: Apache-2.0

import unittest
import os
import tempfile
import shutil
import copy
from pathlib import Path

from spdx_python_model.bindings.v3_0_1 import SHACLObjectSet, JSONLDDeserializer

from datatypes import Subproject

import spdx.spdxutil
import spdx.spdxutil as spdxutil
import spdx.xlsx as xlsx
from config import loadConfig
from spdx_tools.spdx.model.package import Package
from spdx_tools.spdx.model.package import ExternalPackageRefCategory
from spdx_tools.spdx.model.package import PackagePurpose
from spdx_tools.spdx.model.actor import ActorType
from spdx_tools.spdx.model.relationship import RelationshipType
from spdx_tools.spdx.validation.document_validator import validate_full_spdx_document
import spdx_tools.spdx.document_utils as document_utils
import spdx_tools.spdx.spdx_element_utils as spdx_element_utils
from spdx_python_model import v3_0_1 as spdx_3_0
from license_expression import LicenseSymbol
import json

TRIVY_SPDX_FILENAME = "test-trivy-spdx.json"
TEST_TRIVY_SPDX_PATH = os.path.join(os.path.dirname(__file__), "testresources", TRIVY_SPDX_FILENAME)
LARGE_SPDX_FILENAME = "cncf-3-keycloak-spdx.json"
TEST_LARGE_SPDX_PATH = os.path.join(os.path.dirname(__file__), "testresources", LARGE_SPDX_FILENAME)
MATERIALX_CONFIG_FILENAME = "test-materialx-conf.json"
MATERIALX_CONFIG_PATH = os.path.join(os.path.dirname(__file__), "testresources", MATERIALX_CONFIG_FILENAME)
MATERIALX_TRIVY_FILENAME = "MaterialX-2024-08-21-trivy-spdx.json"
MATERIALX_TRIVY_PATH = os.path.join(os.path.dirname(__file__), "testresources", MATERIALX_TRIVY_FILENAME)
ONAP_AAI_CONFIG_FILENAME = "test-onap-aai-conf.json"
ONAP_AAI_CONFIG_PATH = os.path.join(os.path.dirname(__file__), "testresources", ONAP_AAI_CONFIG_FILENAME)
ONAP_AAI_CDSBOM_FILENAME = "onap-aai-cdsbom-spdx.json"
ONAP_AAI_CDSBOM_PATH = os.path.join(os.path.dirname(__file__), "testresources", ONAP_AAI_CDSBOM_FILENAME)
OMP_TESSIA_PROJECT_CONFIG_FILENAME = "test-omp-tessia-project-conf.json"
OMP_TESSIA_PROJECT_CONFIG_PATH = os.path.join(os.path.dirname(__file__), "testresources", OMP_TESSIA_PROJECT_CONFIG_FILENAME)
OMP_TESSIA_PROJECT_CDSBOM_FILENAME = "omp-tessia-project-cdsbom-spdx.json"
OMP_TESSIA_PROJECT_CDSBOM_PATH = os.path.join(os.path.dirname(__file__), "testresources", OMP_TESSIA_PROJECT_CDSBOM_FILENAME)
SECRET_FILE_NAME = ".test-scaffold-secrets.json"
SPDX_TOOLS_JAVA_FILENAME = "spdx-tools-java-git-license-spdx.json"
SPDX_TOOLS_JAVA_PATH = os.path.join(os.path.dirname(__file__), "testresources", SPDX_TOOLS_JAVA_FILENAME)
TEST_MONTH = '2024-08'
TEST_MATERIALX_REPORT_JSON_FILE_NAME = "materialx-2024-08-21.json"
TEST_MATERIALX_REPORT_JSON = os.path.join(os.path.dirname(__file__), "testresources", TEST_MATERIALX_REPORT_JSON_FILE_NAME)
TEST_SPDXV3_FILE_NAME = "spdx.jsonld"
TEST_SPDXV3_FILE = os.path.join(os.path.dirname(__file__), "testresources", TEST_SPDXV3_FILE_NAME)
TEST_SPDXV3_BAD_LICENSE_FILE_NAME = "test-bad-license-spdx-v3.json"
TEST_SPDXV3_BAD_LICENSE_FILE = os.path.join(os.path.dirname(__file__), "testresources", TEST_SPDXV3_BAD_LICENSE_FILE_NAME)

TEST_PACKAGES = {
    "pom.xml" : {
        "spdxId": "SPDXRef-Application-f8f4c07e63afadde",
        "licenseConcluded": "",
        "licenseDeclared": "",
        "version": "",
        "purl": "",
        "dependency": "Spdx-Java-Library CONTAINS"
    },
    "com.google.code.findbugs:jsr305": {
        "spdxId": "SPDXRef-Package-a5a3d0c814baaf49",
        "licenseConcluded": "Apache-2.0",
        "licenseDeclared": "Apache-2.0",
        "version": "3.0.2",
        "purl": "pkg:maven/com.google.code.findbugs/jsr305@3.0.2",
        "dependency": "org.spdx:java-spdx-library DEPENDS_ON"
    },
    "Spdx-Java-Library": {
        "spdxId": "SPDXRef-Filesystem-19f216bbde3b8f09",
        "licenseConcluded": "",
        "licenseDeclared": "",
        "version": "",
        "purl": "",
        "dependency": "SPDXRef-DOCUMENT DESCRIBES"
    },
    "com.google.code.gson:gson": {
        "spdxId": "SPDXRef-Package-6cc7d905fac3347c",
        "licenseConcluded": "Apache-2.0",
        "licenseDeclared": "Apache-2.0",
        "version": "2.8.9",
        "purl": "pkg:maven/com.google.code.gson/gson@2.8.9",
        "dependency": "org.spdx:java-spdx-library DEPENDS_ON"
    },
    "org.apache.commons:commons-lang3": {
        "spdxId": "SPDXRef-Package-9d14d5f84f12114a",
        "version": "3.5",
        "licenseConcluded": "Apache-2.0",
        "licenseDeclared": "Apache-2.0",
        "purl": "pkg:maven/org.apache.commons/commons-lang3@3.5",
        "dependency": "org.spdx:java-spdx-library DEPENDS_ON"
    },
    "org.jsoup:jsoup": {
        "spdxId": "SPDXRef-Package-9d14d5f84f12114a",
        "version": "1.15.3",
        "licenseConcluded": "LicenseRef-The-MIT-License",
        "licenseDeclared": "LicenseRef-The-MIT-License",
        "purl": "pkg:maven/org.jsoup/jsoup@1.15.3",
        "dependency": "org.spdx:java-spdx-library DEPENDS_ON"
    },
    "org.slf4j:slf4j-api": {
        "spdxId": "SPDXRef-Package-27c560513d549c66",
        "version": "2.0.7",
        "licenseConcluded": "LicenseRef-MIT-License",
        "licenseDeclared": "LicenseRef-MIT-License",
        "purl": "pkg:maven/org.slf4j/slf4j-api@2.0.7",
        "dependency": "org.spdx:java-spdx-library DEPENDS_ON"
    },
    "org.spdx:java-spdx-library": {
        "spdxId": "SPDXRef-Package-a5eeefe868200aae",
        "version": "1.1.13-SNAPSHOT",
        "licenseConcluded": "Apache-2.0",
        "licenseDeclared": "Apache-2.0",
        "purl": "pkg:maven/org.spdx/java-spdx-library@1.1.13-SNAPSHOT",
        "dependency": "pom.xml CONTAINS"
    }
}

GITHUB_ORG = "spdx"
GITHUB_REPO = "SpdxJavaLibrary"
MISSING_GRADLE_FILE = "test/build.gradle"
MISSING_GRADLE_ERROR = "the Gradle file could not be parsed"
MISSING_NPM_FILE = "test/packages.json"
MISSING_NPM_ERROR = "the NPM file could not be parsed"

BUILD_ERRORS = {
    "summary": {
        "processed": 30,
        "errors": 2,
        "skipped": 0,
        "by_ecosystem": {
            "npm": {
                "processed": 1,
                "errors": 1,
                "skipped": 0
            },
            "gradle": {
                "processed": 1,
                "errors": 1,
                "skipped": 0
            }
        }
    },
    "errors": [
        {
            "ecosystem": "gradle",
            "file": f"{GITHUB_REPO}/{MISSING_GRADLE_FILE}",
            "task": ":dependencies",
            "error": MISSING_GRADLE_ERROR
        },
        {
            "ecosystem": "npm",
            "file": f"{GITHUB_REPO}/{MISSING_NPM_FILE}",
            "task": ":dependencies",
            "error": MISSING_NPM_ERROR
        }
    ]
}

NO_ERRORS = {
    "summary": {
        "processed": 30,
        "errors": 0,
        "skipped": 0,
        "by_ecosystem": {
            "npm": {
                "processed": 0,
                "errors": 0,
                "skipped": 0
            },
            "gradle": {
                "processed": 30,
                "errors": 0,
                "skipped": 0
            }
        }
    },
    "errors": []
}

MATERIALX_REPO = "MaterialX"
MATERIALX_MISSING_PATH = "javascript/MaterialXView/missing/package.json"
MATERIALX_BUILD_ERRORS = {
    "summary": {
        "processed": 30,
        "errors": 1,
        "skipped": 0,
        "by_ecosystem": {
            "npm": {
                "processed": 30,
                "errors": 1,
                "skipped": 0
            },
            "gradle": {
                "processed": 0,
                "errors": 0,
                "skipped": 0
            }
        }
    },
    "errors": [
        {
            "ecosystem": "npm",
            "file": f"{MATERIALX_REPO}/{MATERIALX_MISSING_PATH}",
            "task": ":dependencies",
            "error": MISSING_NPM_ERROR
        }
    ]
}


'''
Tests Trivy manual agent commands
'''
class TestSpdxUtil(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.trivy_json_path = os.path.join(self.temp_dir.name, TRIVY_SPDX_FILENAME)
        shutil.copy(TEST_TRIVY_SPDX_PATH, self.trivy_json_path)
        self.large_json_path = os.path.join(self.temp_dir.name, LARGE_SPDX_FILENAME)
        shutil.copy(TEST_LARGE_SPDX_PATH, self.large_json_path)
        self.materialx_trivy_path = os.path.join(self.temp_dir.name, MATERIALX_TRIVY_FILENAME)
        shutil.copy(MATERIALX_TRIVY_PATH, self.materialx_trivy_path)
        self.onap_aai_cdsbom_path = os.path.join(self.temp_dir.name, ONAP_AAI_CDSBOM_FILENAME)
        shutil.copy(ONAP_AAI_CDSBOM_PATH, self.onap_aai_cdsbom_path)
        self.omp_tessia_project_cdsbom_path = os.path.join(self.temp_dir.name, OMP_TESSIA_PROJECT_CDSBOM_FILENAME)
        shutil.copy(OMP_TESSIA_PROJECT_CDSBOM_PATH, self.omp_tessia_project_cdsbom_path)
        self.scaffold_home_dir = os.path.join(self.temp_dir.name, "scaffold")
        os.mkdir(self.scaffold_home_dir)
        os.mkdir(os.path.join(self.scaffold_home_dir, 'spdxrepos'))
        self.config_dir = os.path.join(self.scaffold_home_dir, TEST_MONTH)
        os.mkdir(self.config_dir)
        self.materialx_config_path = os.path.join(self.config_dir, MATERIALX_CONFIG_FILENAME)
        shutil.copy(MATERIALX_CONFIG_PATH, self.materialx_config_path)
        self.onap_aai_config_path = os.path.join(self.config_dir, ONAP_AAI_CONFIG_FILENAME)
        shutil.copy(ONAP_AAI_CONFIG_PATH, self.onap_aai_config_path)
        self.omp_tessia_project_config_path = os.path.join(self.config_dir, OMP_TESSIA_PROJECT_CONFIG_FILENAME)
        shutil.copy(OMP_TESSIA_PROJECT_CONFIG_PATH, self.omp_tessia_project_config_path)
        self.spdx_tools_java_path = os.path.join(self.temp_dir.name, SPDX_TOOLS_JAVA_FILENAME)
        shutil.copy(SPDX_TOOLS_JAVA_PATH, self.spdx_tools_java_path)
        self.report_path = os.path.join(self.scaffold_home_dir, TEST_MONTH, "report", "aswf")
        os.makedirs(self.report_path)
        self.report_json_path = os.path.join(self.report_path, "materialx-2024-08-21.json")
        shutil.copy(TEST_MATERIALX_REPORT_JSON, self.report_json_path)
        self.sp = Subproject()
        self.sp._github_org = GITHUB_ORG
        self.license_text_cache = Path(os.path.join(self.temp_dir.name, "license_text_cache"))
        self.license_text_cache.mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        self.temp_dir.cleanup()

    def testNoAssertionInExpressionLicense(self):
        declared = "NOASSERTION AND Apache-2.0"
        licensing = spdxutil.getLicensing()
        licensing.known_symbols['NOASSERTION'] = LicenseSymbol('NOASSERTION')
        extracted_licensing_info = []
        result = spdxutil.fix_license(declared, extracted_licensing_info, licensing, self.license_text_cache)
        self.assertEqual(declared, str(result))

    def testFixLicenseExpressions(self):
        badLicenseStr = "A very bad license and with a worse license"
        spdxJson = {
            "spdxVersion": "SPDX-2.3",
            "dataLicense": "CC0-1.0",
            "SPDXID": "SPDXRef-DOCUMENT",
            "name": "c:/opendaylight-2025-02-05/yangtools",
            "documentNamespace": "http://aquasecurity.github.io/trivy/filesystem/c:/opendaylight-2025-02-05/yangtools-940cad00-18db-4979-8c7c-2ab59c62d70c",
            "creationInfo": {
                "creators": [
                    "Organization: aquasecurity",
                    "Tool: trivy-dev"
                ],
                "created": "2025-02-11T04:23:13Z"
            },
            "packages": [
                {
                    "name": "artifacts/pom.xml",
                    "SPDXID": "SPDXRef-Application-c6a6689e7f3b0f3b",
                    "downloadLocation": "NONE",
                    "filesAnalyzed": False,
                    "licenseConcluded": "Apache-2.0 OR EPL-2.0 AND NOASSERTION",
                    "licenseDeclared": badLicenseStr,
                }
            ]
        }
        jsonFileName = os.path.join(self.temp_dir.name, "spdx.json")
        with open(jsonFileName, "w") as jsonFile:
            json.dump(spdxJson, jsonFile)
        spdxutil.fixLicenseExpressions(jsonFileName)
        with open(jsonFileName, "r") as jsonFile:
            result = json.load(jsonFile)
        declaredResult = result['packages'][0]['licenseDeclared']
        self.assertTrue(declaredResult.startswith('LicenseRef-'))
        self.assertEqual(result['hasExtractedLicensingInfos'][0]['licenseId'], declaredResult)
        self.assertEqual(result['hasExtractedLicensingInfos'][0]['extractedText'], badLicenseStr)

    def testFixLicenseExpressionsNoAssertion(self):
        spdxJson = {
            "spdxVersion": "SPDX-2.3",
            "dataLicense": "CC0-1.0",
            "SPDXID": "SPDXRef-DOCUMENT",
            "name": "c:/opendaylight-2025-02-05/yangtools",
            "documentNamespace": "http://aquasecurity.github.io/trivy/filesystem/c:/opendaylight-2025-02-05/yangtools-940cad00-18db-4979-8c7c-2ab59c62d70c",
            "creationInfo": {
                "creators": [
                    "Organization: aquasecurity",
                    "Tool: trivy-dev"
                ],
                "created": "2025-02-11T04:23:13Z"
            },
            "packages": [
                {
                    "name": "artifacts/pom.xml",
                    "SPDXID": "SPDXRef-Application-c6a6689e7f3b0f3b",
                    "downloadLocation": "NONE",
                    "filesAnalyzed": False,
                    "licenseConcluded": "Apache-2.0 OR EPL-2.0 AND NOASSERTION",
                    "licenseDeclared": "NOASSERTION",
                }
            ]
        }
        jsonFileName = os.path.join(self.temp_dir.name, "spdx-noassertion.json")
        with open(jsonFileName, "w") as jsonFile:
            json.dump(spdxJson, jsonFile)
        spdxutil.fixLicenseExpressions(jsonFileName)
        with open(jsonFileName, "r") as jsonFile:
            result = json.load(jsonFile)
        declaredResult = result['packages'][0]['licenseDeclared']
        self.assertEqual(declaredResult, "NOASSERTION")
        concludedResule = result['packages'][0]['licenseConcluded']
        self.assertEqual(concludedResule, "Apache-2.0 OR EPL-2.0 AND LicenseRef-NOASSERTION")
        self.assertEqual(result['hasExtractedLicensingInfos'][0]['licenseId'], "LicenseRef-NOASSERTION")
        self.assertTrue("could not be found" in result['hasExtractedLicensingInfos'][0]['extractedText'])

    def testFixLicenseExpressionsLicenseRef(self):
        licenseRefStr = "LicenseRef-something"
        complexLicenseRefStr = "Apache-2.0 OR EPL-2.0 AND LicenseRef-complex"
        spdxJson = {
            "spdxVersion": "SPDX-2.3",
            "dataLicense": "CC0-1.0",
            "SPDXID": "SPDXRef-DOCUMENT",
            "name": "c:/opendaylight-2025-02-05/yangtools",
            "documentNamespace": "http://aquasecurity.github.io/trivy/filesystem/c:/opendaylight-2025-02-05/yangtools-940cad00-18db-4979-8c7c-2ab59c62d70c",
            "creationInfo": {
                "creators": [
                    "Organization: aquasecurity",
                    "Tool: trivy-dev"
                ],
                "created": "2025-02-11T04:23:13Z"
            },
            "packages": [
                {
                    "name": "artifacts/pom.xml",
                    "SPDXID": "SPDXRef-Application-c6a6689e7f3b0f3b",
                    "downloadLocation": "NONE",
                    "filesAnalyzed": False,
                    "licenseConcluded": complexLicenseRefStr,
                    "licenseDeclared": licenseRefStr,
                }
            ]
        }
        jsonFileName = os.path.join(self.temp_dir.name, "spdx.json")
        with open(jsonFileName, "w") as jsonFile:
            json.dump(spdxJson, jsonFile)
        spdxutil.fixLicenseExpressions(jsonFileName)
        with open(jsonFileName, "r") as jsonFile:
            result = json.load(jsonFile)
        declaredResult = result['packages'][0]['licenseDeclared']
        self.assertEqual(licenseRefStr, declaredResult)
        concludedResult = result['packages'][0]['licenseConcluded']
        self.assertEqual(complexLicenseRefStr, concludedResult)
        self.assertFalse('hasExtractedLicensingInfos' in result)

    def testCreateXlsx(self):
        spdx_document = spdxutil.parseFile(self.trivy_json_path)
        workbook = xlsx.makeXlsx(spdx_document, BUILD_ERRORS, self.sp)
        ws = workbook['Dependencies']
        self.assertEqual(len(TEST_PACKAGES), ws.max_row-1)
        for i in range(2, ws.max_row+1):
            pkg = TEST_PACKAGES[ws.cell(i, 1).value]
            self.assertIsNotNone(pkg)
            self.assertEqual(pkg['licenseDeclared'], ws.cell(i, 2).value)
            self.assertEqual(pkg['version'], ws.cell(i, 3).value)
            self.assertEqual(pkg['purl'], ws.cell(i, 4).value)
            self.assertEqual(pkg['dependency'], ws.cell(i, 5).value)
        licws = workbook['Extracted Licenses']
        self.assertTrue(licws.max_row > 2)
        for i in range(2, licws.max_row+1):
            if 'The-MIT-License' in licws.cell(i, 1).value:
                self.assertEqual('LicenseRef-The-MIT-License', licws.cell(i, 1).value)
                self.assertTrue('The-MIT-License' in licws.cell(i, 2).value)
                self.assertTrue('represents' in licws.cell(i, 3).value)
            elif 'MIT-License' in licws.cell(i, 1).value:
                self.assertEqual('LicenseRef-MIT-License', licws.cell(i, 1).value)
                self.assertTrue('MIT-License' in licws.cell(i, 2).value)
                self.assertTrue('represents' in licws.cell(i, 3).value)
            else:
                self.fail('Unexpected license row')
        missingws = workbook['Missing Dependencies']
        self.assertTrue(missingws.max_row > 2)
        for i in range(2, missingws.max_row+1):
            if 'gradle' in missingws.cell(i, 2).value:
                self.assertEqual(GITHUB_REPO, missingws.cell(i, 1).value)
                self.assertEqual(MISSING_GRADLE_FILE, missingws.cell(i, 3).value)
                self.assertEqual(MISSING_GRADLE_ERROR, missingws.cell(i, 4).value)
            else:
                self.assertEqual(GITHUB_REPO, missingws.cell(i, 1).value)
                self.assertEqual('npm', missingws.cell(i, 2).value)
                self.assertEqual(MISSING_NPM_FILE, missingws.cell(i, 3).value)
                self.assertEqual(MISSING_NPM_ERROR, missingws.cell(i, 4).value)
        
    def testXlsxMissingDepsHyperlinks(self):
        spdx_document = spdxutil.parseFile(self.trivy_json_path)
        workbook = xlsx.makeXlsx(spdx_document, BUILD_ERRORS, self.sp)
        missingws = workbook['Missing Dependencies']
        self.assertTrue(missingws.max_row > 2)
        for i in range(2, missingws.max_row+1):
            repoHl = missingws.cell(i, 1).hyperlink.target
            self.assertEqual(f"https://github.com/{GITHUB_ORG}/{GITHUB_REPO}", repoHl)
            if 'gradle' in missingws.cell(i, 2).value:
                fileHl = missingws.cell(i, 3).hyperlink.target
                self.assertEqual(f"https://github.com/{GITHUB_ORG}/{GITHUB_REPO}/blob/HEAD/{MISSING_GRADLE_FILE}", fileHl)
            else:
                fileHl = missingws.cell(i, 3).hyperlink.target
                self.assertEqual(f"https://github.com/{GITHUB_ORG}/{GITHUB_REPO}/blob/HEAD/{MISSING_NPM_FILE}", fileHl)

        commitHyperlinkSp = copy.deepcopy(self.sp)
        commit = "2ea52ca683a8681c950da1f37fd687d29b00c329"
        commitHyperlinkSp._code_repos = {
            GITHUB_REPO : commit
        }
        workbook = xlsx.makeXlsx(spdx_document, BUILD_ERRORS, commitHyperlinkSp)
        missingws = workbook['Missing Dependencies']
        self.assertTrue(missingws.max_row > 2)
        for i in range(2, missingws.max_row+1):
            repoHl = missingws.cell(i, 1).hyperlink.target
            self.assertEqual(f"https://github.com/{GITHUB_ORG}/{GITHUB_REPO}", repoHl)
            if 'gradle' in missingws.cell(i, 2).value:
                fileHl = missingws.cell(i, 3).hyperlink.target
                self.assertEqual(f"https://github.com/{GITHUB_ORG}/{GITHUB_REPO}/blob/{commit}/{MISSING_GRADLE_FILE}", fileHl)
            else:
                fileHl = missingws.cell(i, 3).hyperlink.target
                self.assertEqual(f"https://github.com/{GITHUB_ORG}/{GITHUB_REPO}/blob/{commit}/{MISSING_NPM_FILE}", fileHl)

        branchHyperlinkSp = copy.deepcopy(self.sp)
        branch = "mybranch"
        branchHyperlinkSp._github_branch = branch
        workbook = xlsx.makeXlsx(spdx_document, BUILD_ERRORS, branchHyperlinkSp)
        missingws = workbook['Missing Dependencies']
        self.assertTrue(missingws.max_row > 2)
        for i in range(2, missingws.max_row+1):
            repoHl = missingws.cell(i, 1).hyperlink
            self.assertEqual(f"https://github.com/{GITHUB_ORG}/{GITHUB_REPO}", repoHl.target)
            if 'gradle' in missingws.cell(i, 2).value:
                fileHl = missingws.cell(i, 3).hyperlink
                self.assertEqual(f"https://github.com/{GITHUB_ORG}/{GITHUB_REPO}/blob/{branch}/{MISSING_GRADLE_FILE}", fileHl.target)
            else:
                fileHl = missingws.cell(i, 3).hyperlink
                self.assertEqual(f"https://github.com/{GITHUB_ORG}/{GITHUB_REPO}/blob/{branch}/{MISSING_NPM_FILE}", fileHl.target)

    def testLargeXlsx(self):
        spdx_document = spdxutil.parseFile(self.large_json_path)
        workbook = xlsx.makeXlsx(spdx_document, BUILD_ERRORS, self.sp)
        ws = workbook['Dependencies']
        self.assertTrue(ws.max_row > 1000)
        # TEMP
        # xlsxpath = os.path.join(self.temp_dir.name, "sample_report.xlsx")
        # xlsx.saveXlsx(workbook, xlsxpath)
        # pdb.set_trace()
        
    def testGetScancodeLicenseText(self):
        for f in self.license_text_cache.iterdir():
            if f.is_file():
                f.unlink()
        # test uncached
        licenseKey = 'LicenseRef-scancode-nvidia-gov'
        result = spdxutil.getScancodeLicenseText(licenseKey, self.license_text_cache)
        self.assertIn('NVIDIA Corporation', result)
        # test cached
        result = spdxutil.getScancodeLicenseText(licenseKey, self.license_text_cache)
        self.assertIn('NVIDIA Corporation', result)
        # test missing
        result = spdxutil.getScancodeLicenseText('LicenseRef-scancode-not-in-DB', self.license_text_cache)
        self.assertIn('not found', result)

    def testFixLicenses(self):
        licensing = spdxutil.getLicensing()
        extracted_licensing_info = []
        result = spdxutil.fix_license('CC-BY-3.0+', extracted_licensing_info, licensing, self.license_text_cache)
        self.assertEqual('LicenseRef-CC-BY-3.0-', str(result))
        self.assertEqual(1, len(extracted_licensing_info))
        license_declared = licensing.parse('GPL-2.0-or-later AND some-random-declared-id')
        license_concluded = licensing.parse('some-random-concluded-id AND some-random-declared-id')
        result_declared = spdxutil.fix_license(license_declared, extracted_licensing_info, licensing, self.license_text_cache)
        self.assertTrue('AND' in str(result_declared))
        self.assertTrue('GPL-2.0-or-later' in str(result_declared))
        self.assertTrue('LicenseRef-' in str(result_declared))
        result_concluded = spdxutil.fix_license(license_concluded, extracted_licensing_info, licensing, self.license_text_cache)
        self.assertTrue('LicenseRef-' in str(result_concluded))
        self.assertEqual(3, len(extracted_licensing_info))
        found_declared = False
        found_concluded = False
        found_noassertion = False
        for extracted in extracted_licensing_info:
            if 'some-random-concluded-id' in extracted.extracted_text:
                found_concluded = True
            elif 'some-random-declared-id' in extracted.extracted_text:
                found_declared = True
        self.assertTrue(found_concluded)
        self.assertTrue(found_declared)
        extracted_licensing_info = []
        result = spdxutil.fix_license('LicenseRef-scancode-nvidia-gov AND LicenseRef-scancode-secret-labs-2011', extracted_licensing_info, licensing, self.license_text_cache)
        self.assertIn('LicenseRef-scancode-nvidia-gov', str(result))
        self.assertIn('LicenseRef-scancode-secret-labs-2011', str(result))
        self.assertEqual(2, len(extracted_licensing_info))
        if extracted_licensing_info[0].license_id == 'LicenseRef-scancode-nvidia-gov':
            self.assertIn('NVIDIA Corporation', extracted_licensing_info[0].extracted_text)
            self.assertEqual('LicenseRef-scancode-secret-labs-2011', extracted_licensing_info[1].license_id)
        elif extracted_licensing_info[0].license_id == 'LicenseRef-scancode-secret-labs-2011':
            self.assertEqual('LicenseRef-scancode-nvidia-gov', extracted_licensing_info[1].license_id)
            self.assertIn('NVIDIA Corporation', extracted_licensing_info[1].extracted_text)
        else:
            self.fail(f'Unexpected license ID {extracted_licensing_info[0].license_id}')

    def testRegressionToolsJava(self):
        self.maxDiff = None
        spdx_document = spdxutil.parseFile(self.spdx_tools_java_path)
        cfg = loadConfig(self.materialx_config_path, self.scaffold_home_dir, SECRET_FILE_NAME)
        prj = cfg._projects['aswf']
        sp = prj._subprojects['spdx-tools-java']
        self.assertTrue(spdxutil.augmentTrivyDocument(spdx_document, cfg, prj, sp, NO_ERRORS))
        errors = validate_full_spdx_document(spdx_document)
        self.assertFalse(errors)
        
    def testFixLargeDocument(self):
        self.maxDiff = None
        spdx_document = spdxutil.parseFile(self.large_json_path)
        cfg = loadConfig(self.materialx_config_path, self.scaffold_home_dir, SECRET_FILE_NAME)
        prj = cfg._projects['cncf-3']
        sp = prj._subprojects['keycloak']
        self.assertTrue(spdxutil.augmentTrivyDocument(spdx_document, cfg, prj, sp, NO_ERRORS))
        # takes too long - errors = validate_full_spdx_document(spdx_document)
        # self.assertFalse(errors)
            
    def testRemoveDupPackages(self):
        self.maxDiff = None
        spdx_document = spdxutil.parseFile(self.materialx_trivy_path)
        cfg = loadConfig(self.materialx_config_path, self.scaffold_home_dir, SECRET_FILE_NAME)
        cfg._storepath = str(self.scaffold_home_dir)
        prj = cfg._projects['aswf']
        sp = prj._subprojects['materialx']
        self.assertTrue(spdxutil.augmentTrivyDocument(spdx_document, cfg, prj, sp, NO_ERRORS))
        pkgids = []
        for pkg in spdx_document.packages:
            self.assertFalse(pkg.spdx_id in pkgids)
            pkgids.append(pkg.spdx_id)

    def testAugmentScancodeLicenseId(self):
        self.maxDiff = None
        spdx_document = spdxutil.parseFile(self.materialx_trivy_path)
        cfg = loadConfig(self.materialx_config_path, self.scaffold_home_dir, SECRET_FILE_NAME)
        cfg._storepath = str(self.scaffold_home_dir)
        prj = cfg._projects['aswf']
        sp = prj._subprojects['materialx']
        self.assertTrue(spdxutil.augmentTrivyDocument(spdx_document, cfg, prj, sp, NO_ERRORS))
        found = False
        for lic in spdx_document.extracted_licensing_info:
            if lic.license_id == 'LicenseRef-scancode-nvidia-gov':
                found = True
                self.assertIn('NVIDIA Corporation', lic.extracted_text)
                break
        self.assertTrue(found)


    def testAddVersionSupplier(self):
        self.maxDiff = None
        spdx_document = spdxutil.parseFile(self.materialx_trivy_path)
        cfg = loadConfig(self.materialx_config_path, self.scaffold_home_dir, SECRET_FILE_NAME)
        cfg._storepath = str(self.scaffold_home_dir)
        prj = cfg._projects['aswf']
        sp = prj._subprojects['materialx']
        self.assertTrue(spdxutil.augmentTrivyDocument(spdx_document, cfg, prj, sp, NO_ERRORS))
        fixed_pkg = None
        for pkg in spdx_document.packages:
            if pkg.spdx_id == 'SPDXRef-Application-95ffd6aeac0971a4':
                fixed_pkg = pkg
                break
        self.assertTrue(fixed_pkg)
        self.assertEqual(sp._code_repos["MaterialX"], fixed_pkg.version)
        self.assertEqual('Linux Foundation Project ' + prj._name, fixed_pkg.supplier.name)

    def testErrorProcessing(self):
        self.maxDiff = None
        spdx_document = spdxutil.parseFile(self.materialx_trivy_path)
        cfg = loadConfig(self.materialx_config_path, self.scaffold_home_dir, SECRET_FILE_NAME)
        cfg._storepath = str(self.scaffold_home_dir)
        prj = cfg._projects['aswf']
        sp = prj._subprojects['materialx']
        self.assertTrue(spdxutil.augmentTrivyDocument(spdx_document, cfg, prj, sp, MATERIALX_BUILD_ERRORS))
        noAssertionRelated = []
        for relationship in spdx_document.relationships:
            if relationship.related_spdx_element_id == "NOASSERTION":
                noAssertionRelated.append(relationship)
        self.assertEqual(1, len(noAssertionRelated))
        self.assertEqual(RelationshipType.DEPENDS_ON, noAssertionRelated[0].relationship_type)
        self.assertEqual('SPDXRef-aswf-materialx-MaterialX', noAssertionRelated[0].spdx_element_id)

    def testOnapRegression(self):
        self.maxDiff = None
        spdx_document = spdxutil.parseFile(self.onap_aai_cdsbom_path)
        cfg = loadConfig(self.onap_aai_config_path, self.scaffold_home_dir, SECRET_FILE_NAME)
        cfg._storepath = str(self.scaffold_home_dir)
        prj = cfg._projects['onap']
        sp = prj._subprojects['aai']
        self.assertTrue(spdxutil.augmentTrivyDocument(spdx_document, cfg, prj, sp, NO_ERRORS))

    def testFixTrivyDocument(self):
        self.maxDiff = None
        spdx_document = spdxutil.parseFile(self.materialx_trivy_path)
        cfg = loadConfig(self.materialx_config_path, self.scaffold_home_dir, SECRET_FILE_NAME)
        cfg._storepath = str(self.scaffold_home_dir)
        prj = cfg._projects['aswf']
        sp = prj._subprojects['materialx']
        self.assertTrue(spdxutil.augmentTrivyDocument(spdx_document, cfg, prj, sp, NO_ERRORS))
        for relationship in spdx_document.relationships:
            if relationship.relationship_type == RelationshipType.DESCRIBES and relationship.spdx_element_id == 'SPDXRef-DOCUMENT' and \
                    spdx_element_utils.get_element_type_from_spdx_id(relationship.related_spdx_element_id, spdx_document) == Package:
                describes = document_utils.get_element_from_spdx_id(spdx_document, relationship.related_spdx_element_id)
        self.assertEqual('aswf.materialx', describes.name)
        self.assertEqual('Apache-2.0', str(describes.license_declared))
        
        self.assertEqual('Apache-2.0 AND LicenseRef-Apache-2.0-Pixar-modified AND (Apache-2.0 AND MIT) AND MIT AND (MIT OR GPL-2.0) AND BSD-3-Clause AND BSL-1.0 AND ISC AND Zlib AND LicenseRef-Public-domain', str(describes.license_concluded))
        contained = []
        for relationship in spdx_document.relationships:
            if relationship.relationship_type == RelationshipType.CONTAINS and relationship.spdx_element_id == describes.spdx_id:
                repo_pkg = document_utils.get_element_from_spdx_id(spdx_document, relationship.related_spdx_element_id)
                contained.append(repo_pkg)
                if repo_pkg.name == 'MaterialX':
                    materialx_pkg = repo_pkg
        self.assertEqual(3, len(contained))
        self.assertEqual('Apache-2.0', str(materialx_pkg.license_declared))
        self.assertEqual('Apache-2.0 AND LicenseRef-Apache-2.0-Pixar-modified AND (Apache-2.0 AND MIT) AND MIT AND (MIT OR GPL-2.0) AND BSD-3-Clause AND BSL-1.0 AND ISC AND Zlib AND LicenseRef-Public-domain', str(materialx_pkg.license_concluded))
        self.assertEqual('https://github.com/AcademySoftwareFoundation/MaterialX/archive/153a803c46181319fd782ef8426ff58a2e885d82.zip', materialx_pkg.download_location)
        self.assertEqual(1, len(materialx_pkg.external_references))
        self.assertEqual(ExternalPackageRefCategory.PACKAGE_MANAGER, materialx_pkg.external_references[0].category)
        self.assertEqual('purl', materialx_pkg.external_references[0].reference_type)
        self.assertEqual('pkg:github/AcademySoftwareFoundation/MaterialX@153a803c46181319fd782ef8426ff58a2e885d82', materialx_pkg.external_references[0].locator)
        self.assertEqual('153a803c46181319fd782ef8426ff58a2e885d82', materialx_pkg.version)
        self.assertEqual(PackagePurpose.SOURCE, materialx_pkg.primary_package_purpose)
        self.assertEqual(ActorType.ORGANIZATION, materialx_pkg.supplier.actor_type)
        self.assertEqual('Linux Foundation Project aswf', materialx_pkg.supplier.name)
        # Check for fixing up the contains relationships
        fixed_relationships = []
        for relationship in spdx_document.relationships:
            if relationship.related_spdx_element_id == 'SPDXRef-Application-95ffd6aeac0971a4':
                fixed_relationships.append(relationship)
        self.assertEqual(1, len(fixed_relationships))
        self.assertEqual(RelationshipType.CONTAINS, fixed_relationships[0].relationship_type)
        # Check the annotation fixes
        found_annotation = False
        # TODO make sure the package attribution text is removed
        for annotation in spdx_document.annotations:
            if annotation.annotation_comment == 'Class: lang-pkgs':
                found_annotation = True
        self.assertTrue(found_annotation)
        
        # Test for modification to creation info
        found_scaffold = False
        found_lf = False
        for creator in spdx_document.creation_info.creators:
            if creator.name == 'Scaffold' and creator.actor_type == ActorType.TOOL:
                found_scaffold = True
            if creator.name == 'Linux Foundation' and creator.actor_type == ActorType.ORGANIZATION:
                found_lf = True
        self.assertTrue(found_scaffold)
        self.assertTrue(found_lf)
        errors = validate_full_spdx_document(spdx_document)
        self.assertFalse(errors)

    def testOmpRegression(self):
        self.maxDiff = None
        spdx_document = spdxutil.parseFile(self.omp_tessia_project_cdsbom_path)
        cfg = loadConfig(self.omp_tessia_project_config_path, self.scaffold_home_dir, SECRET_FILE_NAME)
        cfg._storepath = str(self.scaffold_home_dir)
        prj = cfg._projects['omp']
        sp = prj._subprojects['tessia-project']
        self.assertTrue(spdxutil.augmentTrivyDocument(spdx_document, cfg, prj, sp, NO_ERRORS))

    def testFixSpdxV3File(self):
        testFilePath = os.path.join(self.temp_dir.name, TEST_SPDXV3_FILE_NAME)
        shutil.copy(TEST_SPDXV3_FILE, testFilePath)
        spdxutil.fixSpdxV3File(testFilePath)
        objectset = SHACLObjectSet()
        with open(testFilePath, 'r') as spdxfile:
            JSONLDDeserializer().read(spdxfile, objectset)
        # check for SBOM
        for doc in objectset.foreach_type("SpdxDocument"):
            found_sbom = False
            for root in doc.rootElement:
                if root in objectset.foreach_type("software_Sbom"):
                    found_sbom = True
                    self.assertTrue(root.rootElement)
        # Make sure there is no document describes
        for relationship in objectset.foreach_type("Relationship"):
            self.assertNotEqual(relationship.relationshipType, spdx_3_0.RelationshipType.describes)

    def testRegressionBadLicenseFixSpdxV3File(self):
        testFilePath = os.path.join(self.temp_dir.name, TEST_SPDXV3_BAD_LICENSE_FILE_NAME)
        shutil.copy(TEST_SPDXV3_BAD_LICENSE_FILE, testFilePath)
        spdxutil.fixSpdxV3File(testFilePath)
        objectset = SHACLObjectSet()
        with open(testFilePath, 'r') as spdxfile:
            JSONLDDeserializer().read(spdxfile, objectset)
        found = False
        for invalid in objectset.foreach_type("simplelicensing_LicenseExpression"):
            if invalid.simplelicensing_licenseExpression == "389-exception":
                found = True
                self.assertTrue(invalid.comment.startswith("Unexpected listed license exception"))
        self.assertTrue(found)

    def testFixTagValue(self):
        testFilePath = os.path.join(self.temp_dir.name, "BadSpdx.spdx")
        resultFilePath = os.path.join(self.temp_dir.name, "GoodSpdx.spdx")
        badSpdxStrings = [
            "# this is just a comment\n",
            "LicenseConcluded: LicenseRef-test_invalid\n",
            "LicenseRef-testinvalid+\n",
            "LicenseConcluded: <beginText>LicenseRef-test$invalid WITH LicenseRef-test_invalid+\n",
            "LicenseConcluded: LicenseRef-test_invalid AND LicenseRef-test-valid\n",
            "LicenseConcluded: LicenseRef-test_invalid<endText>\n",
            "LicenseConcluded: LicenseRef-valid-License-ref\n"
        ]
        goodSpdxStrings = [
            "# this is just a comment\n",
            "LicenseConcluded: LicenseRef-test-invalid\n",
            "LicenseRef-testinvalid-\n",
            "LicenseConcluded: <beginText>LicenseRef-test-invalid WITH LicenseRef-test-invalid-\n",
            "LicenseConcluded: LicenseRef-test-invalid AND LicenseRef-test-valid\n",
            "LicenseConcluded: LicenseRef-test-invalid<endText>\n",
            "LicenseConcluded: LicenseRef-valid-License-ref\n"
        ]
        with open(testFilePath, 'w') as f:
            f.writelines(badSpdxStrings)
        spdx.spdxutil.fixSpdxTagValue(testFilePath, resultFilePath)
        with open(resultFilePath, 'r') as f:
            result = f.readlines()
        self.assertEqual(goodSpdxStrings, result)
if __name__ == '__main__':
    unittest.main()
        