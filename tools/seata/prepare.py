"""Provision only a NEW local Seata 2.5.0 demonstration kit. No server started."""
import argparse
import hashlib
import shutil
import tarfile
import urllib.request
import zipfile
from pathlib import Path

VERSION = "2.5.0"
DIST = "apache-seata-2.5.0-incubating-bin"
SOURCE = "seata-all-2.5.0-sources.jar"
BOOTSTRAP = "org/apache/seata/core/rpc/netty/NettyServerBootstrap.java"
ARCHIVE_HASH = ("44052638019e19dc7cf530a83ffdb0284972db5a69d1224c9ba4bc77fde4545f"
                "330545f414278977e5d8390b289c106401d29631d43576d1665cf7df94f52ac7")
SOURCE_HASH = "5701ca259fd3a63a87d7992f7ea27374b3371a4157834cfdef57945048cdb5a7"
BOOTSTRAP_HASH = "ceb8ddded0bfe4a32344e9296d58b4ebeedcf24b1549966a53d5bd958fb518dd"
LIB_HASH = "d9e181906ef8dc8f34260e04f24307d454a814b32024b015bafad6a5dbc8638b"
PINNED = {
    "seata-server.jar": "1eee5700a5651ca6bedb4b36a3c10287244488d6cb0dbb00c60c17fd026c945a",
    "application.yml": "5a2f99ea4c5e889c1efb9b47bf58d7e5f7bfca026c5051475a64eb6756f3f359",
    "NettyServerBootstrap.java": BOOTSTRAP_HASH,
}


def digest(path, algorithm="sha256"):
    h = hashlib.new(algorithm)
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def verify(path, expected):
    if (path.is_symlink() or not path.is_file()
            or digest(path, "sha512" if len(expected) == 128 else "sha256") != expected):
        raise RuntimeError(f"Seata digest mismatch or missing file: {path.name}")


def validate_home(home):
    home = Path(home).resolve()
    for name, expected in PINNED.items():
        verify(home / name, expected)
    lib = home / "lib"
    if not lib.is_dir() or lib.is_symlink():
        raise RuntimeError("Missing Seata lib")
    h = hashlib.sha256()
    for jar in sorted(lib.iterdir(), key=lambda f: f.name):
        if jar.is_symlink() or not jar.is_file() or jar.suffix != ".jar":
            raise RuntimeError("Unrecognized classpath entry")
        h.update((jar.name + ":" + digest(jar) + "\n").encode())
    if h.hexdigest() != LIB_HASH:
        raise RuntimeError("Seata lib digest mismatch")
    return home


def restrict(code):
    # Apache Seata v2.5.0 -h changes the advertised IP, not Netty's bind(port).
    local = ".localAddress(new InetSocketAddress(port))"
    bind = "this.serverBootstrap.bind(port).sync();"
    if code.count(local) != 1 or code.count(bind) != 1:
        raise RuntimeError("Unsupported Seata network bootstrap")
    return ("// Modified by RentWise for local demos: restrict both addresses to IPv4 loopback.\n"
            + code.replace(local, '.localAddress(new InetSocketAddress("127.0.0.1", port))')
                  .replace(bind, 'this.serverBootstrap.bind(new InetSocketAddress("127.0.0.1", port)).sync();'))


def obtain(local, folder, name, url, expected):
    target = local or folder / name
    if not local:
        with urllib.request.urlopen(url, timeout=120) as src, target.open("xb") as dst:
            shutil.copyfileobj(src, dst)
    verify(target, expected)
    return target


def prepare(home, archive=None, sources=None):
    home.mkdir(mode=0o700, parents=True, exist_ok=False)
    tar = obtain(archive, home, DIST + ".tar.gz",
                 f"https://archive.apache.org/dist/incubator/seata/{VERSION}/{DIST}.tar.gz", ARCHIVE_HASH)
    jar = obtain(sources, home, SOURCE,
                 f"https://repo.maven.apache.org/maven2/org/apache/seata/seata-all/{VERSION}/{SOURCE}", SOURCE_HASH)
    (home / "lib").mkdir()
    root = DIST + "/seata-server/"
    allowed = {root + "target/seata-server.jar": "seata-server.jar", root + "conf/application.yml": "application.yml",
               DIST + "/DISCLAIMER": "DISCLAIMER", root + "LICENSE": "LICENSE", root + "NOTICE": "NOTICE"}
    with tarfile.open(tar, "r:gz") as package:
        for member in package:
            if not member.isfile():
                continue
            name = member.name.removeprefix("./")
            leaf = Path(name).name
            if (name == root + "lib/" + leaf and leaf.endswith(".jar")
                    and not leaf.startswith("seata-metrics-exporter-prometheus-")):
                dest = home / "lib" / leaf
            elif name in allowed:
                dest = home / allowed[name]
            else:
                continue
            with package.extractfile(member) as f, dest.open("xb") as out:
                shutil.copyfileobj(f, out)
    with zipfile.ZipFile(jar) as z:
        for src, dest in ((BOOTSTRAP, "NettyServerBootstrap.java"),
                          ("META-INF/NOTICE", "SOURCE-NOTICE"), ("META-INF/LICENSE", "SOURCE-LICENSE")):
            (home / dest).write_bytes(z.read(src))
    validate_home(home)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, required=True, help="New external directory for RW_SEATA_HOME")
    parser.add_argument("--archive", type=Path, help="Verified Apache binary distribution (local tar.gz)")
    parser.add_argument("--sources", type=Path, help="Verified seata-all 2.5.0 sources jar")
    args = parser.parse_args()
    if args.home.resolve().is_relative_to(Path(__file__).resolve().parents[2]):
        parser.error("Choose a fresh directory outside the project")
    try:
        prepare(args.home, args.archive, args.sources)
    except Exception as exc:
        raise SystemExit("Seata kit preparation failed: " + (str(exc) if isinstance(exc, RuntimeError)
                        else type(exc).__name__) + ". Check paths, network and pins. Retry in a NEW directory.") from None
    print("Verified Seata 2.5.0 kit. Set RW_SEATA_HOME to the supplied directory.")
