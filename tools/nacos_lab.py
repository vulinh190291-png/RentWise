"""Windows T09 loopback-only Nacos 3.0.3 and F4 cache-header demonstration.

  python -B tools/nacos_lab.py serve --jar <nacos-server.jar> --parent <private-temp-dir>
  python -B tools/nacos_lab.py refresh --parent <same-dir> --group <printed-group> --runtime <RW_RUN_DIR>

Use RW_NACOS_PORT and RW_NACOS_GROUP from the first command for local_run.py demo.
Stop the dependent services before Ctrl+C. The original installation is never run in place.
"""
import argparse
import base64
import contextlib
from dataclasses import dataclass
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import subprocess
import sys
import time
from urllib.parse import urlencode
import zipfile

from database_recovery import archive_dir, private_dir

# Guard applies to these exact HTTP / gRPC / JRaft implementations only.
DIGEST = 'd9e85ad367a6c67497932a579e048e951360f3fbfe8440f4285ecdbb6bcd0ee0'
IP = '127.0.0.1'
DATA_ID = 'city-directory-cache-seconds'


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


@dataclass(frozen=True)
class Lab:
    port: int
    group: str
    pid: int
    home: Path

    @property
    def identity(self):
        return dict(port=self.port, group=self.group, pid=self.pid)


def validate(port, group):
    require(type(port) is int and 12000 <= port <= 48000, 'Expected private high port, not shared Nacos')
    require(re.fullmatch('RENTWISE_T09_[0-9a-f]{12}', group), 'Expected fresh T09 group')


def parse_listeners(output, pid):
    found = set()
    for row in output.splitlines():
        parts = row.split()
        if len(parts) != 5 or parts[0] != b'TCP' or parts[-1] != str(pid).encode():
            continue
        if parts[2] not in (b'0.0.0.0:0', b'[::]:0'):
            continue
        host, port = parts[1].rsplit(b':', 1)
        require(host == b'127.0.0.1', 'Non-loopback listener on selected PID')
        found.add(int(port))
    return found


def listeners(pid):
    exe = Path(os.environ['SystemRoot']) / 'System32/netstat.exe'
    return parse_listeners(subprocess.check_output([str(exe), '-ano'], timeout=10), pid)


def request(port, path, method='GET', body=None):
    # Direct connection, no redirects, no inherited proxies or authentication.
    conn = http.client.HTTPConnection(IP, port, timeout=4)
    try:
        headers = {'Content-Type': 'application/x-www-form-urlencoded'} if body else {}
        conn.request(method, path, body, headers)
        response = conn.getresponse()
        return response.status, response.getheader('Cache-Control', ''), response.read(262144)
    finally:
        conn.close()


def hosts(lab):
    args = urlencode({'serviceName': 'gateway-service', 'groupName': lab.group})
    status, _, data = request(lab.port, '/nacos/v1/ns/instance/list?' + args)
    require(status == 200, f'Nacos discovery GET HTTP {status}')
    return json.loads(data)['hosts']


def config(lab, method):
    fields = dict(group=lab.group, dataId=DATA_ID)
    path = '/nacos/v1/cs/configs'
    body = None
    if method == 'POST':
        body = urlencode(dict(fields, content='37'))
    else:
        path += '?' + urlencode(fields)
    status, _, data = request(lab.port, path, method, body)
    if method == 'GET':
        if status == 404 and data.strip() == b'config data not exist':
            return None
        require(status == 200, f'Nacos Config GET HTTP {status}')
        return data.decode()
    require(status == 200 and data.strip() == b'true', f'Nacos Config {method} failed (HTTP {status})')


def prepare(jar, home, port):
    # Extract only code and resources from the pinned boot JAR. Its data, conf and
    # logs are not inputs. Preserve BOOT-INF/classpath.idx order without loading plugins.
    with Path(jar).open('rb') as stream:
        require(hashlib.sha256(stream.read()).hexdigest() == DIGEST, 'Unreviewed Nacos JAR or version')
        with zipfile.ZipFile(stream) as package:
            cp = ['classes']
            for library in package.read('BOOT-INF/classpath.idx').decode().splitlines():
                match = re.fullmatch(r'- "BOOT-INF/lib/([^/\\]+\.jar)"', library)
                require(match, 'Unrecognized boot library')
                cp.append('lib/' + match[1])
            for name in package.namelist():
                if name.startswith(('BOOT-INF/classes/', 'BOOT-INF/lib/')) and not name.endswith('/'):
                    target = home / name[len('BOOT-INF/'):]
                    target.parent.mkdir(exist_ok=True, parents=True)
                    target.write_bytes(package.read(name))
    env = {k: v for k, v in os.environ.items() if k.upper() in {
        'SYSTEMROOT', 'WINDIR', 'PATH', 'TEMP', 'TMP', 'USERPROFILE', 'LOCALAPPDATA', 'APPDATA', 'JAVA_HOME'}}
    java, compiler = shutil.which('java'), shutil.which('javac')
    require(java and compiler, 'Use JDK 17 with javac and java on PATH')
    (home / 'conf').mkdir()
    (home / 'conf/application.properties').write_text(
        'nacos.core.auth.server.identity.key=rw' + secrets.token_hex(6) + '\n'
        'nacos.core.auth.server.identity.value=' + secrets.token_hex(32) + '\n'
        'nacos.core.auth.plugin.nacos.token.secret.key=' + base64.b64encode(secrets.token_bytes(48)).decode() + '\n',
        encoding='ascii')
    settings = {'nacos.home': home, 'user.home': home, 'java.net.preferIPv4Stack': 'true',
                'server.address': IP, 'nacos.remote.grpc.listen.ip': IP, 'nacos.server.ip': IP,
                'nacos.inetutils.ip-address': IP, 'nacos.standalone': 'true', 'nacos.deployment.type': 'server',
                'nacos.server.main.port': port, 'server.port': port, 'server.tomcat.accesslog.enabled': 'false',
                'nacos.core.api.compatibility.client.enabled': 'true',
                'spring.config.additional-location': 'file:./conf/'}
    # Same process-local JDK 17 selector workaround as tools/backend05/local.py.
    java_cmd = [java, '-Djdk.net.unixdomain.tmpdir=.', '-XX:ActiveProcessorCount=2', '-Xms128m', '-Xmx512m',
                *[f'-D{k}={v}' for k, v in settings.items()], '-cp', os.pathsep.join(cp), 'NacosLoopback']
    source = Path(__file__).with_name('NacosLoopback.java').resolve()
    with (home / 'prepare.log').open('xb') as stream:
        compile_cp = os.pathsep.join(['classes', 'lib/grpc-api-1.68.2.jar', 'lib/grpc-netty-shaded-1.68.2.jar'])
        for command in ([compiler, '-proc:none', '-encoding', 'UTF-8', '-cp', compile_cp, '-d', 'classes', str(source)],
                        [*java_cmd, '--check']):
            proc = subprocess.run(command, cwd=home, env=env, stdin=subprocess.DEVNULL,
                                  stdout=stream, stderr=subprocess.STDOUT, timeout=35)
            require(proc.returncode == 0, 'Nacos loopback preflight failed; inspect private prepare.log')
    return java_cmd, env


def expected_ports(port):
    return {port, port + 1000, port + 1001, port - 1000}


def complete(ports, port):
    # The CP subsystem can defer JRaft startup. Restrict every opened listener.
    return {port, port + 1000, port + 1001} <= ports <= expected_ports(port)


@contextlib.contextmanager
def isolated_nacos(jar, parent, port=18848):
    require(os.name == 'nt', 'This Nacos lab uses Windows per-PID listener checks')
    group = 'RENTWISE_T09_' + secrets.token_hex(6)
    validate(port, group)
    home = archive_dir(Path(parent) / group)
    home.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    private_dir(home)
    (home / 'logs').mkdir()
    expected = expected_ports(port)
    for candidate in expected:
        with socket.socket() as sock:
            sock.bind((IP, candidate))
    cmd, env = prepare(jar, home, port)
    ticket = home / 'owned.json'
    with (home / 'server.log').open('xb') as log:
        process = subprocess.Popen(cmd, cwd=home, env=env, stdin=subprocess.DEVNULL, stdout=log,
                                   stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
        lab = Lab(port, group, process.pid, home)
        try:
            deadline = time.monotonic() + 105
            start_failure = 'waiting for listener set'
            while time.monotonic() < deadline:
                require(process.poll() is None, 'Nacos process exited; inspect private server.log')
                seen = listeners(process.pid)
                require(seen <= expected, 'Unexpected Nacos port')
                if complete(seen, port):
                    try:
                        require(hosts(lab) == [], 'Unexpected discovery members in new group')
                        require(config(lab, 'GET') is None, 'Unexpected configuration in new group')
                    except (OSError, http.client.HTTPException, RuntimeError) as exc:
                        start_failure = str(exc) if type(exc) is RuntimeError else type(exc).__name__
                    else:
                        break
                time.sleep(.6)
            else:
                raise RuntimeError('Nacos readiness failed: ' + start_failure)
            ticket.write_text(json.dumps(lab.identity), encoding='ascii')
            yield lab
        finally:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=15)
            ticket.unlink(missing_ok=True)
            require(not listeners(process.pid), 'Owned Nacos PID still listening')


def validate_owner(lab):
    validate(lab.port, lab.group)
    ticket = lab.home / 'owned.json'
    require(ticket.is_file() and not ticket.is_symlink() and lab.home.name == lab.group and
            json.loads(ticket.read_text(encoding='ascii')) == lab.identity, 'No live matching T09 ticket')
    require(complete(listeners(lab.pid), lab.port), 'Nacos listener ownership changed')


def validate_live(lab, port, pid):
    validate_owner(lab)
    require(port in listeners(pid), 'Gateway listener ownership changed')
    group = hosts(lab)
    require(len(group) == 1 and group[0]['ip'] == IP and group[0]['port'] == port and
            group[0]['healthy'] and group[0]['enabled'], 'Unexpected Gateway registration')


def directory(port):
    status, headers, body = request(port, '/api/content/cities')
    require(status == 200, f'Eight-city lookup failed (HTTP {status})')
    cities = json.loads(body)
    age = re.search(r'\bmax-age=(\d+)\b', headers)
    require(isinstance(cities, list) and len(cities) == 8 and age and 'private' in headers, 'Directory or header mismatch')
    return int(age[1]), cities


def restore_config(lab):
    current = config(lab, 'GET')
    if current is None:
        return
    require(current == '37', 'Refusing to delete unexpected configuration')
    config(lab, 'DELETE')
    for _ in range(25):
        current = config(lab, 'GET')
        if current is None:
            return
        require(current == '37', 'Refusing to touch unexpected cleanup value')
        time.sleep(.2)
    raise RuntimeError('Nacos delete not yet visible')


def verify_refresh(lab, record):
    require(record['mode'] == 'demo' and record['status'] == 'ready', 'Expected ready technical demo')
    port, pid = record['ports']['gateway'], record['children']['gateway']
    validate_live(lab, port, pid)
    require(config(lab, 'GET') is None, 'Configuration already exists; not modifying it')
    age, cities = directory(port)
    require(age == 0, 'Expected initial max-age=0')

    def observe(expected):
        for _ in range(25):
            now, latest = directory(port)
            require(latest == cities, 'Eight-city payload changed')
            if now == expected:
                validate_live(lab, port, pid)
                return
            time.sleep(1)
        raise RuntimeError(f'Expected max-age={expected} was not observed')

    try:
        config(lab, 'POST')
        observe(37)
        require(config(lab, 'GET') == '37', 'Configuration was not visible')
    finally:
        validate_owner(lab)
        restore_config(lab)
    observe(0)
    return dict(dataId=DATA_ID, group=lab.group, nacosPid=lab.pid, gatewayPid=pid,
                maxAge=[0, 37, 0], cities=8, payloadUnchanged=True, configAbsent=True,
                scope='Fresh HTTP requests only. Browser-cached entries may live until expiry.')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=('serve', 'check', 'refresh'))
    p.add_argument('--jar', type=Path)
    p.add_argument('--port', type=int, default=18848)
    p.add_argument('--parent', type=Path, required=True, help='Private working directory outside checkout')
    p.add_argument('--group')
    p.add_argument('--runtime', type=Path)
    p.add_argument('--evidence', type=Path)
    args = p.parse_args()
    if args.action == 'refresh':
        require(args.runtime and args.group, 'Use --group and --runtime for refresh')
        validate(args.port, args.group)
        home = archive_dir(args.parent / args.group)
        identity = json.loads((home / 'owned.json').read_text(encoding='ascii'))
        lab = Lab(args.port, args.group, identity['pid'], home)
        result = verify_refresh(lab, json.loads((args.runtime / 'state.json').read_text(encoding='utf-8')))
        print(json.dumps(result))
    else:
        require(args.jar, 'Use --jar with the verified original distribution')
        with isolated_nacos(args.jar, args.parent, args.port) as lab:
            print(json.dumps(lab.identity), flush=True)
            if args.action == 'serve':
                while True:
                    time.sleep(3)
                    validate_owner(lab)
            result = {**lab.identity, 'loopbackOnly': sorted(listeners(lab.pid)),
                      'version': '3.0.3', 'jarSha256': DIGEST, 'namingEmpty': True, 'configAbsent': True}
        result['ownedPidStopped'] = True
    if args.evidence:
        with args.evidence.open('x', encoding='utf-8') as target:
            json.dump(result, target, indent=2)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        pass
    except Exception as exc:
        print('Stopped:', str(exc) if type(exc) is RuntimeError else type(exc).__name__, file=sys.stderr)
        sys.exit(1)
