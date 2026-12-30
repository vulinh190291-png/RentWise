"""Exercise a fresh, local Compose installation from a clean checkout; never adopts existing projects.

Requires Docker with Linux containers, Node, Chromium and Playwright (PLAYWRIGHT_MODULE).
Runs the existing real browser journey, then verifies retained rows read-only after restart.
The generated private environment and named volumes are retained. Never prints raw Compose logs.
"""
from pathlib import Path
from http.client import HTTPConnection
import os
import json
import re
import secrets
import socket
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
LABEL = 'com.docker.compose.project'


def require(value, message):
    if not value:
        raise RuntimeError(message)


def run(args, *, env, phase, timeout=45):
    print('CHECK', phase, flush=True)
    try:
        proc = subprocess.run(args, cwd=ROOT, env=env, timeout=timeout, capture_output=True,
                              text=True, encoding='utf-8', errors='replace')
    except (subprocess.TimeoutExpired, OSError) as exc:
        raise RuntimeError(f'{phase} ({type(exc).__name__})') from None
    if proc.returncode:
        # Only phase names, not exception bodies/SQL, arbitrary Docker output or credentials.
        browser_phases = re.findall(r'^PASS ([\w ,;().:>\-]{1,100})\r?$', proc.stdout, re.M)
        if browser_phases:
            print('Last completed browser step:', browser_phases[-1], flush=True)
        if 'image identities' in phase or 'running application IDs' in phase:
            for kind in ('Unversioned image', 'wrong Git revision label', 'Invalid Linux image identity',
                         'digest missing or malformed', 'Image identity rejected', 'clean release checkout',
                         'Running container image differs', 'Drift in checkout'):
                if kind in proc.stderr:
                    print('Release check:', kind, flush=True)
        # Report a fixed category when supported by the actual message. No raw upstream responses.
        known = ((r'no space left on device','disk full'),
                 (r'(?i)toomanyrequests|429 too many requests','registry rate limit'),
                 (r'(?i)manifest unknown|no matching manifest','image manifest unavailable'),
                 (r'(?i)container .* is unhealthy|dependency failed to start','service health or dependency'),
                 (r'(?i)port is already allocated|address already in use','port conflict'),
                 (r'(?i)i/o timeout|context deadline exceeded|TLS handshake timeout','network or engine timeout'))
        category = next((label for pattern,label in known if re.search(pattern,proc.stderr)),None)
        raise RuntimeError(f'{phase} (exit {proc.returncode})'+(f': {category}' if category else ''))
    return proc.stdout.strip()


def local_socket(host):
    return host.startswith(('unix:///', 'npipe:////./pipe/'))


def clean_env():
    return {k:v for k,v in os.environ.items() if not k.upper().startswith(('RW_', 'COMPOSE_', 'AMAP_'))}


def check_map_routes(port, configured=False):
    """Require a real same-origin proxy even in a credential-free deployment."""
    for path, expected in [('/map-local/health', 200),
                           ('/map-local/config', 200 if configured else 503),
                           ('/_AMapService/unknown', 404 if configured else 503)]:
        conn = HTTPConnection('127.0.0.1', int(port), timeout=5)
        try:
            conn.request('GET', path, headers={'Origin': f'http://127.0.0.1:{port}'})
            response = conn.getresponse()
            require(response.status == expected and response.headers.get_content_type() == 'application/json',
                    'Incorrect map route status or content type')
            data = json.loads(response.read(4096))
            if path.endswith('/health'):
                require(data == {'configured': configured}, 'Map configuration mismatch')
            elif not configured:
                require(data.get('code') == 'unconfigured', 'Missing explicit map fallback')
            elif path.endswith('/config'):
                require(set(data) == {'key', 'serviceHost'} and data['key'] and data['serviceHost'] == '/_AMapService',
                        'Incorrect public map configuration')
        finally:
            conn.close()
    print('PASS map proxy routes', flush=True)


def check_personal_backup(backup):
    tables = json.loads((backup/'manifest.json').read_text(encoding='utf-8'))['tables']
    for table in ('personal_favorite','personal_reading','personal_preference','personal_compare'):
        require(tables['training.'+table]['rows'] == 1, 'Missing retained synthetic data in '+table)


def verify_existing_target_refusal(args, env):
    result = subprocess.run(args, cwd=ROOT, env=env, capture_output=True, text=True, timeout=90)
    require(result.returncode == 1 and 'target already exists; refusing before any CREATE' in result.stderr,
            'Existing restore target did not produce the expected refusal')
    print('PASS existing restore target refused before creation', flush=True)


def ports():
    sockets = [socket.socket() for _ in range(2)]
    try:
        for sock in sockets:
            sock.bind(('127.0.0.1', 0))
        return [str(sock.getsockname()[1]) for sock in sockets]
    finally:
        for sock in sockets:
            sock.close()


def main():
    env = clean_env()
    require(not env.get('DOCKER_HOST') or local_socket(env['DOCKER_HOST']), 'Requires a local Docker socket')
    cmd = lambda args, phase, timeout=45: run(args, env=env, phase=phase, timeout=timeout)
    require(not cmd(['git','status','--porcelain'], 'clean checkout'), 'Start from a clean checkout')
    revision = cmd(['git','rev-parse','HEAD'], 'source revision')
    require(re.fullmatch(r'[0-9a-f]{40}', revision), 'Unexpected revision')
    docker = lambda *args, phase: cmd(['docker',*args], phase)
    context = docker('context','show',phase='local context')
    require(local_socket(docker('context','inspect',context,'--format','{{.Endpoints.docker.Host}}',
                                phase='local endpoint')), 'Remote Docker contexts are not supported')
    require(docker('info','--format','{{.OSType}}',phase='Engine')=='linux', 'Requires Linux containers')
    cmd(['node','-e',"const p=require(process.env.PLAYWRIGHT_MODULE||'playwright');"
         "(async()=>{const b=await p.chromium.launch({channel:process.env.PLAYWRIGHT_CHANNEL||"
         "(process.platform==='win32'?'msedge':undefined)});await b.close()})().catch(()=>process.exit(1))"],
        'Playwright and Chromium')
    project = 'rw-e7-'+secrets.token_hex(8)
    for kind,args in [('containers',['ps','-aq']),('volumes',['volume','ls','-q']),('networks',['network','ls','-q'])]:
        require(not docker(*args,'--filter',f'label={LABEL}={project}',phase=f'fresh {kind}'),
                'Refusing to adopt existing Compose resources')
    # Reject colliding default resource names, including volumes without a Compose label.
    where=lambda kind:set(docker(kind,'ls','--format','{{.Name}}',phase=f'check {kind} names').splitlines())
    require(all(f'{project}_{n}' not in where('volume') for n in ('mysql-data','nacos-data')), 'Volume name taken')
    require(project+'_stack' not in where('network'), 'Network name taken')
    path = Path(tempfile.mkdtemp(prefix=project+'-'))
    require(not path.resolve().is_relative_to(ROOT), 'Use a private temporary directory outside checkout')
    private = path/'compose.env'
    cmd([sys.executable,'-B','deploy/compose/create-env.py','--output',str(private)],'private environment')
    web,console=ports()
    env.update(RW_WEB_PORT=web,RW_NACOS_CONSOLE_PORT=console,RW_IMAGE_TAG=revision,RW_BUILD_REVISION=revision,
               RW_COMPOSE_PROJECT=project,RW_VERIFY_ENV_FILE=str(private))
    # Keep port and revision choices with the retained volume credentials for operator recovery.
    with private.open('a',encoding='ascii') as f:
        f.write(f'RW_WEB_PORT={web}\nRW_NACOS_CONSOLE_PORT={console}\nRW_IMAGE_TAG={revision}\nRW_BUILD_REVISION={revision}\n')
    print(f'Isolated project: {project}; private configuration retained in {path}',flush=True)
    compose = lambda args, phase, timeout=60: cmd(['docker','compose','-p',project,'--env-file',str(private),
                                                   '-f','compose.yaml',*args],phase,timeout)
    browser=['node','frontend/tests/delivery-compose.cjs']
    manifest=[sys.executable,'-B','tools/release_images.py']
    manifest_args=['--project',project,'--env-file',str(private),'--manifest',str(path/'images.json')]
    compose(['config','-q'],'Compose model')
    try:
        compose(['build'],'image build',1500)
        start=['up','-d','--no-build','--wait','--wait-timeout','320']
        compose(start,'initial service health',480)
        check_map_routes(web)
        cmd(manifest+['record']+manifest_args,'record image identities')
        output=cmd(browser,'new installation and personal workspace browser journeys',300)
        for step in re.findall(r'^PASS ([\w ,;().:>\-]{1,120})$',output,re.M):
            print('PASS',step,flush=True)
        found=re.search(r'^For the read-only restart check: --verify-retained ([a-f0-9]{64})$',output,re.M)
        require(found,'Browser did not complete its persisted-record check')
        compose(['stop','-t','30'],'stop only owned services',180)
        require(not compose(['ps','--status','running','-q'],'verify own services stopped'), 'Service still running')
        compose(start,'restart same volumes and images',480)
        cmd(manifest+['verify','--running']+manifest_args,'verify identical images and running application IDs')
        cmd(browser+['--verify-retained',found[1]],'read-only retained records',120)
        apps=['frontend','gateway','learning','profile','content']
        compose(['stop','-t','30',*apps],'quiesce owned application writers and Worker',180)
        require(not compose(['ps','--status','running','-q',*apps],'verify stop before backup'),
                'Application still running; refusing snapshot')
        dbargs=['--project',project,'--env-file',str(private)]
        cmd([sys.executable,'-B','tools/verify_v004.py']+dbargs,
            'V003 migration in separate schemas including failure guards',420)
        bundle=['--directory',str(path/'backup')]
        restore_suffix='restore_e7'
        recovery=[sys.executable,'-B','tools/database_recovery.py']
        cmd(recovery+['backup','--writers-stopped','--suffix','compose']+dbargs+bundle,'backup all three schemas',420)
        check_personal_backup(path/'backup')
        cmd(recovery+['restore','--suffix',restore_suffix]+dbargs+bundle,'restore into absent schemas and re-read',420)
        verify_existing_target_refusal(recovery+['restore','--suffix',restore_suffix]+dbargs+bundle,env)
        cmd([sys.executable,'-B','tools/check_release_data.py','--suffix',restore_suffix]+dbargs,
            'restored schema and D1/D3 release gates',90)
    except BaseException:
        # Restricted format: known service names and actual state/health only.
        try:
            for line in compose(['ps','-a','--format','{{.Service}} {{.State}} {{.Health}}'],'service state').splitlines():
                if re.fullmatch(r'[\w-]+ [a-z]+( [a-z()]+)?',line.strip()):
                    print(line.strip(),flush=True)
        except RuntimeError:
            print('Service state could not be read',flush=True)
        raise
    finally:
        compose(['down','--timeout','30'],'release only owned containers/network; retain volumes',180)
        require(not docker('ps','-aq','--filter',f'label={LABEL}={project}',phase='owned processes released'),
                'Owned container remains')
    print('PASS fresh Linux containers, browser journey, restart, three-schema backup and verified restore',flush=True)


if __name__=='__main__':
    try:
        main()
    except (RuntimeError,OSError) as e:
        sys.exit(str(e))
