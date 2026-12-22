"""Record or verify immutable identities for an already-built local Compose release.

Read-only Docker operations. No environment values, container inspection, SQL,
push, tags or release creation. Run from the clean versioned checkout.
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
APPS = ('gateway', 'learning', 'profile', 'content', 'frontend', 'map-proxy')
DIGEST = r'sha256:[0-9a-f]{64}'
FIELDS = '{{println .Id}}{{.Os}}/{{println .Architecture}}'
DIGESTS = '{{json (index . "RepoDigests")}}'
APP_FORMAT = FIELDS + ('{{with (index .Config "Labels")}}'
                       '{{println (json (index . "org.opencontainers.image.revision"))}}'
                       '{{else}}{{println "null"}}{{end}}') + DIGESTS
EXTERNAL_FORMAT = FIELDS + '{{println "null"}}' + DIGESTS


def command(argv, env=None):
    task = subprocess.run(argv, cwd=ROOT, env=env, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, encoding='utf-8', errors='replace', timeout=90)
    if task.returncode:
        # Compose stderr may echo values from a malformed environment file.
        raise ValueError(f'{argv[0]} failed ({task.returncode}); check the checkout, Compose model and local images')
    return task.stdout.strip()


def app_refs(project, revision, tracing):
    return {f'{project}-{app}:{revision}' + ('-tracing' if tracing and app not in ('frontend', 'map-proxy') else '')
            for app in APPS}


def validate_refs(refs, expected):
    if not expected <= refs or any(ref.endswith(':latest') or ':' not in ref.rsplit('/', 1)[-1] for ref in refs):
        raise ValueError('Unversioned image or wrong Compose application tags')


def identity(output, revision):
    image, platform, label, digests = output.strip().splitlines()
    if not re.fullmatch(DIGEST, image) or not re.fullmatch(r'linux/[a-zA-Z0-9_]+', platform):
        raise ValueError('Invalid Linux image identity')
    if revision and json.loads(label) != revision:
        raise ValueError('Built image has the wrong Git revision label')
    digests = json.loads(digests) or []
    if (not revision and not digests) or not all(re.fullmatch(r'[^\s@]+@' + DIGEST, d) for d in digests):
        raise ValueError('Registry digest missing or malformed')
    return {'id': image, 'platform': platform, 'digests': sorted(digests)}


def save(path, manifest):
    with path.open('x', encoding='utf-8') as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
        f.write('\n')


def matches(path, manifest):
    return json.loads(path.read_text(encoding='utf-8')) == manifest


def check_started(args, env, manifest):
    # Read image IDs only. Never collect the container environment.
    for app in APPS:
        container = command(args + ['ps', '--status', 'running', '-q', app], env)
        if not re.fullmatch(r'[0-9a-f]{12,64}', container):
            raise ValueError('Expected one running container for ' + app)
        ref = next(r for r in manifest['images'] if r.startswith(manifest['project'] + '-' + app + ':'))
        if command(['docker', 'inspect', '--format', '{{.Image}}', container]) != manifest['images'][ref]['id']:
            raise ValueError('Running container image differs from manifest: ' + app)


def snapshot(project, env_file, tracing, running=False):
    if not re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,62}', project):
        raise ValueError('Specify a stable lowercase Compose project name')
    if not env_file.is_file():
        raise ValueError('Private Compose environment file does not exist')
    if command(['git', 'status', '--porcelain', '--untracked-files=normal']):
        raise ValueError('Use a clean release checkout; keep the manifest outside it')
    sha = command(['git', 'rev-parse', 'HEAD'])
    if not re.fullmatch(r'[0-9a-f]{40}', sha):
        raise ValueError('Expected a full Git commit SHA')
    env = dict(os.environ, RW_IMAGE_TAG=sha, RW_BUILD_REVISION=sha)
    args = ['docker', 'compose', '-p', project, '--env-file', str(env_file.resolve()), '-f', 'compose.yaml']
    if tracing:
        args += ['-f', 'compose.tracing.yaml']
    refs = set(command(args + ['config', '--images'], env).splitlines())
    apps = app_refs(project, sha, tracing)
    validate_refs(refs, apps)
    images = {}
    for ref in sorted(refs):
        # Registry images can omit Config.Labels entirely. Inspect revision only for our builds.
        fmt = APP_FORMAT if ref in apps else EXTERNAL_FORMAT
        try:
            images[ref] = identity(command(['docker', 'image', 'inspect', '--format', fmt, ref]),
                                   sha if ref in apps else None)
        except ValueError as exc:
            # Do not export docker stderr or any fields from container environments.
            raise ValueError(f'Image identity rejected ({ref}): {exc}') from None
    manifest = {'format': 1, 'commit': sha, 'project': project, 'tracing': tracing, 'images': images}
    if running:
        check_started(args, env, manifest)
    return manifest


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=('record', 'verify'))
    p.add_argument('--project', required=True)
    p.add_argument('--env-file', type=Path, required=True)
    p.add_argument('--manifest', type=Path, required=True)
    p.add_argument('--tracing', action='store_true')
    p.add_argument('--running', action='store_true', help='Also compare the five running application image IDs')
    args = p.parse_args()
    if args.manifest.resolve().is_relative_to(ROOT):
        p.exit(2, 'Keep release manifests outside the checkout.\n')
    try:
        m = snapshot(args.project, args.env_file, args.tracing, args.running)
        if args.action == 'record':
            save(args.manifest, m)
        elif not matches(args.manifest, m):
            raise ValueError('Drift in checkout, project, mode or image identity; do not deploy')
        print(f'{args.action} passed: {m["commit"]}, {len(m["images"])} images')
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        sys.exit(str(exc))


if __name__ == '__main__':
    main()
