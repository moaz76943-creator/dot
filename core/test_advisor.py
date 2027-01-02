import dataclasses
import json
import pathlib
import subprocess
import sys
import unittest
from advisor import parse_profile,advise

ROOT=pathlib.Path(__file__).parent

def fixture(**kw):
    p={'schema':'app-planner-v1','stacks':['flutter'],'targets':['android','ios','web'],'changes':['ui','localization'],'executor':'github_cpu','host':'linux','architecture':'x86_64','capabilities':['flutter','dart','git','jdk','gradle','android_sdk','browser','artifact_storage'],'evidence':{},'release_requested':False}
    p.update(kw);return p

def plan(**kw):return advise(parse_profile(fixture(**kw)))
def task(result,id):return next(x for x in result['tasks'] if x['id']==id)

class Tests(unittest.TestCase):
    def test_immutable(self):
        x=fixture(); p=parse_profile(x);x['targets'].append('backend')
        self.assertNotIn('backend',p.targets)
        with self.assertRaises(dataclasses.FrozenInstanceError):p.host='macos'
    def test_linux_ios_hold(self):self.assertEqual(task(plan(),'build_ios')['status'],'HOLD_ENVIRONMENT')
    def test_android_available_not_executed(self):
        t=task(plan(),'build_android');self.assertEqual(t['status'],'PLAN_ONLY_DECLARED_AVAILABLE');self.assertFalse(t['executed'])
    def test_mac_missing_xcode(self):self.assertEqual(task(plan(host='macos',executor='laptop'),'build_ios')['status'],'HOLD_MISSING_CAPABILITY')
    def test_mac_declared_xcode(self):
        p=plan(host='macos',executor='laptop',capabilities=['flutter','dart','xcode','swift'])
        self.assertEqual(task(p,'build_ios')['status'],'PLAN_ONLY_DECLARED_AVAILABLE')
    def test_phone_hold(self):
        p=plan(host='android_termux',executor='phone');self.assertEqual(task(p,'build_android')['status'],'HOLD_ENVIRONMENT')
    def test_unknown_environment(self):self.assertEqual(task(plan(architecture='unknown'),'build_android')['status'],'HOLD_ENVIRONMENT')
    def test_backend_no_invented_stack(self):
        p=plan(stacks=['backend'],targets=['backend'],changes=['migration','auth'])
        self.assertEqual(task(p,'backend_analysis')['status'],'MANUAL_REVIEW_REQUIRED');self.assertEqual(task(p,'migration_fixture')['status'],'HOLD_MISSING_CAPABILITY')
        self.assertIn('security',{x['id'] for x in p['gates']})
    def test_web_and_android_native(self):
        p=plan(stacks=['web','android'],targets=['web','android']); self.assertIn('Playwright',task(p,'web_analysis')['tool_candidates']);self.assertIn('Android Lint',task(p,'android_analysis')['tool_candidates'])
    def test_native_ios(self):self.assertIn('XCTest',task(plan(stacks=['ios'],targets=['ios']),'ios_analysis')['tool_candidates'])
    def test_report_never_releases(self):
        a=plan(release_requested=True,evidence={'unit':'pass_reported','build':'fail_reported'}); g={x['id']:x for x in a['gates']}
        self.assertEqual(g['unit']['status'],'HOLD_UNVERIFIED_REPORT');self.assertEqual(g['build']['status'],'HOLD_REPORTED_FAILURE');self.assertIn('release_review',g);self.assertFalse(a['production_ready'])
    def test_gates(self):
        g={x['id'] for x in plan()['gates']};self.assertTrue({'source_lock','secret_scan','dependency_license','rollback','backup','accessibility','localization','docs'}<=g)
    def test_bad_target(self):
        with self.assertRaises(ValueError):parse_profile(fixture(stacks=['backend']))
    def test_wrong_type(self):
        with self.assertRaises(ValueError):parse_profile(fixture(release_requested=1))
    def test_injected_field(self):
        with self.assertRaises(ValueError):parse_profile(fixture(commands=['echo test']))
    def test_unknown_enum(self):
        with self.assertRaises(ValueError):parse_profile(fixture(capabilities=['custom-script']))
    def test_duplicate(self):
        with self.assertRaises(ValueError):parse_profile(fixture(stacks=['flutter','flutter']))
    def test_credential_field(self):
        with self.assertRaises(ValueError):parse_profile(fixture(evidence={'token':'pass_reported'}))
    def test_cli(self):
        r=subprocess.run([sys.executable,'-B',str(ROOT/'advisor.py')],input=json.dumps(fixture()).encode(),stdout=subprocess.PIPE,check=True)
        self.assertFalse(json.loads(r.stdout)['executed'])
    def test_cli_bad_duplicated_key(self):
        r=subprocess.run([sys.executable,'-B',str(ROOT/'advisor.py')],input=b'{"host":"linux","host":"macos"}',stdout=subprocess.PIPE);self.assertEqual(r.returncode,2);self.assertEqual(json.loads(r.stdout)['status'],'HOLD_INVALID_PROFILE')
    def test_cli_size_bound(self):
        r=subprocess.run([sys.executable,'-B',str(ROOT/'advisor.py')],input=b' '*32769,stdout=subprocess.PIPE);self.assertEqual(r.returncode,2)
