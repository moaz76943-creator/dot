"""Immutable app capacity profile and non-executing test-plan advisor."""
from __future__ import annotations
from dataclasses import dataclass
import json
import sys

MAX_INPUT=32768
STACKS=frozenset({'flutter','android','ios','web','backend'})
TARGETS=frozenset({'android','ios','web','backend'})
CHANGES=frozenset({'ui','localization','accessibility','dependency','auth','data','api','build','release','docs','storage','migration','performance'})
CAPS=frozenset({'python','dart','flutter','android_sdk','jdk','gradle','xcode','swift','node','browser','docker','network','device_android','device_ios','git','database_fixture','artifact_storage'})
EVIDENCE=frozenset({'source_lock','unit','accessibility','localization','build','dependency_license','secret_scan','integration','rollback','docs','backup','device_review','migration','security','performance','release_review'})
STATES=frozenset({'unknown','pass_reported','fail_reported','not_run'})
RELATIONS={'flutter':{'android','ios','web'},'android':{'android'},'ios':{'ios'},'web':{'web'},'backend':{'backend'}}
HOSTS=frozenset({'linux','macos','windows','android_termux','unknown'})
EXECUTORS=frozenset({'laptop','github_cpu','phone','unknown'})

@dataclass(frozen=True, slots=True)
class Profile:
    stacks: tuple[str,...]
    targets: tuple[str,...]
    changes: tuple[str,...]
    executor: str
    host: str
    architecture: str
    capabilities: tuple[str,...]
    evidence: tuple[tuple[str,str],...]
    release_requested: bool


def _enum(value, allowed, name):
    if not isinstance(value,str) or value not in allowed: raise ValueError(f'invalid {name}')
    return value


def _enums(value, allowed, name, required=False):
    if not isinstance(value,list) or len(value)>len(allowed) or (required and not value): raise ValueError(f'invalid {name}')
    vals=tuple(_enum(i,allowed,name) for i in value)
    if len(set(vals))!=len(vals): raise ValueError(f'duplicate {name}')
    return tuple(sorted(vals))


def parse_profile(data):
    required={'schema','stacks','targets','changes','executor','host','architecture','capabilities','evidence','release_requested'}
    if type(data) is not dict or set(data)!=required or data['schema']!='app-planner-v1': raise ValueError('profile schema/fields')
    stacks=_enums(data['stacks'],STACKS,'stacks',True); targets=_enums(data['targets'],TARGETS,'targets',True)
    if any(not any(t in RELATIONS[s] for s in stacks) for t in targets): raise ValueError('target has no declared stack')
    changes=_enums(data['changes'],CHANGES,'changes',True)
    executor=_enum(data['executor'],EXECUTORS,'executor');host=_enum(data['host'],HOSTS,'host')
    arch=_enum(data['architecture'],{'x86_64','arm64','unknown'},'architecture')
    if (executor=='phone')!=(host=='android_termux') and executor!='unknown' and host!='unknown': raise ValueError('phone/host contradiction')
    if executor=='github_cpu' and host=='android_termux':raise ValueError('unsupported executor host')
    caps=_enums(data['capabilities'],CAPS,'capabilities')
    ev=data['evidence']
    if type(ev) is not dict or len(ev)>len(EVIDENCE):raise ValueError('evidence map')
    evidence=tuple(sorted((_enum(k,EVIDENCE,'evidence id'),_enum(v,STATES,'evidence state')) for k,v in ev.items()))
    if type(data['release_requested']) is not bool: raise ValueError('release_requested')
    return Profile(stacks,targets,changes,executor,host,arch,caps,evidence,data['release_requested'])


def advise(p):
    if not isinstance(p,Profile):raise ValueError('parsed profile required')
    caps=set(p.capabilities); ev=dict(p.evidence); tasks=[]
    def item(key,tool,purpose,required=(),hosts=None,manual=False):
        missing=sorted(set(required)-caps)
        blocked=(hosts is not None and p.host not in hosts) or p.host=='unknown' or p.executor=='unknown' or p.architecture=='unknown'
        if key.startswith(('build_','device_')) and p.executor=='phone': blocked=True
        tasks.append({'id':key,'tool_candidates':list(tool),'purpose':purpose,'required_capabilities':list(required),'missing_declared_capabilities':missing,'status':'HOLD_ENVIRONMENT' if blocked else 'HOLD_MISSING_CAPABILITY' if missing else 'MANUAL_REVIEW_REQUIRED' if manual else 'PLAN_ONLY_DECLARED_AVAILABLE','executed':False})
    item('source_identity',('Git',),'Read exact revision and dependency locks; review diff; preserve source identity.',('git',))
    for stack in p.stacks:
        if stack=='flutter':
            item('flutter_analysis',('Flutter analyzer','Flutter test'),'Static checks, unit/widget tests, golden visual and semantics tests.',('flutter','dart'))
        if stack=='android':
            item('android_analysis',('Android Lint','JUnit'),'Lint, local JVM and instrumentation test plan; no emulator claim.',('jdk','gradle','android_sdk'))
        if stack=='ios':
            item('ios_analysis',('Swift Testing','XCTest'),'Unit and UI tests on qualified macOS/Xcode.',('xcode','swift'),{'macos'})
        if stack=='web':
            item('web_analysis',('Project test runner','Playwright','axe-core'),'Unit, DOM/browser and keyboard/accessibility checks; exact project runner must be reviewed.',('node','browser'))
        if stack=='backend':
            item('backend_analysis',('Project-native test runner','Contract tests'),'Identify actual language/build tool from lockfiles; run isolated request/response and regression tests.',(),manual=True)
    for target in p.targets:
        if target=='android':
            req=('flutter','dart','android_sdk','jdk','gradle') if 'flutter' in p.stacks else ('android_sdk','jdk','gradle')
            item('build_android',('Flutter build','Android Gradle Plugin') if 'flutter' in p.stacks else ('Android Gradle Plugin',),'Debug build first; release signing separate authorized stage, no keys read.',req,{'linux','macos','windows'})
            item('device_android',('Android instrumentation','TalkBack'),'Real device interactions, accessibility and representative API/device matrix.',('device_android',),manual=True)
        if target=='ios':
            req=('flutter','dart','xcode','swift') if 'flutter' in p.stacks else ('xcode','swift')
            item('build_ios',('Flutter build','Xcode') if 'flutter' in p.stacks else ('Xcode',),'Build on macOS with appropriate SDK; no cross-host release promise.',req,{'macos'})
            item('device_ios',('XCTest','VoiceOver'),'Real device interactions, accessibility and signing validation separately.',('device_ios','xcode'),{'macos'},manual=True)
        if target=='web':
            req=('flutter','dart','browser') if 'flutter' in p.stacks else ('node','browser')
            item('build_web',('Flutter web build',) if 'flutter' in p.stacks else ('Project-native bundler',),'Production artifact and browser compatibility; no framework assumption.',req,{'linux','macos','windows'})
        if target=='backend':
            item('build_backend',('Project-native build tool',),'Reproducible artifact, migrations in disposable test DB and deployment dry-run.',(),{'linux','macos','windows'},manual=True)
    item('dependencies_license',('Lockfile audit','SBOM/license scanner'),'Verify exact licenses, dependency integrity and authorized vulnerability review; no installs or updates.',(),manual=True)
    item('secret_scan',('Local secret scanner',),'Review redacted findings only; never collect keys; keep credentials out of artifacts.',(),manual=True)
    item('backup_rollback',('Git','Project backup/restore mechanism'),'Preserve rollback point and test restore on disposable fixture; verify backup scope and expiry.',('git','artifact_storage'),manual=True)
    change=set(p.changes)
    if change&{'ui','accessibility','localization','release'}:
        item('accessible_localized_ui',('Platform accessibility inspector','Project localization tests'),'Keyboard/focus, screen reader, text scale, contrast, RTL, overflow, locale fallback and placeholders.',(),manual=True)
    if change&{'auth','api','data','storage','migration','release'}:
        item('security_integration',('Project integration tests','Contract fixtures'),'Authorization and least privilege; isolated synthetic data; verify migration rollback and error handling.',(),manual=True)
    if 'migration' in change: item('migration_fixture',('Project migration tests',),'Forward/backward schema and restore practice on disposable fixtures.',('database_fixture',),manual=True)
    if 'performance' in change or 'release' in change:item('performance_profile',('Project-native profiler',),'Measure on representative device/fixture; compare same workload; no invented budget or result.',(),manual=True)
    item('documentation',('Markdown','Project test reports'),'Record reproducible commands only after inspection, exact tool versions, assumptions, limitations and handoff.',(),manual=True)
    gates={'source_lock','unit','build','dependency_license','secret_scan','integration','rollback','docs','backup'}
    if set(p.targets)&{'android','ios','web'}:gates|={'accessibility','localization','device_review'}
    if change&{'auth','data','storage','api','migration'}:gates.add('security')
    if 'migration' in change:gates.add('migration')
    if change&{'performance','release'}:gates.add('performance')
    if p.release_requested or 'release' in change:gates.add('release_review')
    gate_rows=[{'id':i,'reported':ev.get(i,'unknown'),'independently_verified':False,'status':'HOLD_UNVERIFIED_REPORT' if ev.get(i)=='pass_reported' else 'HOLD_REPORTED_FAILURE' if ev.get(i)=='fail_reported' else 'HOLD_NO_EVIDENCE'} for i in sorted(gates)]
    return {'schema':'app-advice-v1','profile_immutable':True,'scope':'planning only; no execution, deployment, credentials or paid/network actions','tasks':tasks,'gates':gate_rows,'release_status':'HOLD_REQUIRES_INDEPENDENT_EVIDENCE_AND_AUTHORIZATION','production_ready':False,'executed':False,'environment_verified':False}


def _no_duplicates(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('duplicate JSON key')
        d[k]=v
    return d


def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1)
        if len(raw)>MAX_INPUT:raise ValueError('profile too large')
        data=json.loads(raw.decode('utf-8'),object_pairs_hook=_no_duplicates,parse_constant=lambda _: (_ for _ in ()).throw(ValueError('nonfinite JSON')))
        result=advise(parse_profile(data));print(json.dumps(result,indent=2,ensure_ascii=True));return 0
    except (ValueError,TypeError,UnicodeError,RecursionError):
        print(json.dumps({'schema':'app-advice-v1','status':'HOLD_INVALID_PROFILE','executed':False,'production_ready':False}));return 2

if __name__=='__main__': raise SystemExit(main())
