"""GitHub에서 받은 어비스X4 ZIP과 동봉 파일의 SHA-256을 검사한다."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import BadZipFile, ZipFile


def hash_stream(stream):
    return hashlib.file_digest(stream, "sha256").hexdigest()


def verify(archive):
    root = Path(__file__).resolve().parents[1]
    package = json.loads((root / "release-manifest.json").read_text("utf-8"))["package"]
    if archive.stat().st_size != package["size"]:
        raise ValueError("배포 ZIP의 크기가 릴리스 명세와 다릅니다.")
    with archive.open("rb") as stream:
        if hash_stream(stream) != package["sha256"]:
            raise ValueError("배포 ZIP의 SHA-256이 릴리스 명세와 다릅니다.")

    prefix = Path(package["filename"]).stem + "/"
    with ZipFile(archive) as z:
        names = z.namelist()
        checksum_file = prefix + "SHA256SUMS.txt"
        checksums = {}
        for line in z.read(checksum_file).decode("utf-8-sig").splitlines():
            checksum, name = line.split("  ", 1)
            checksums[prefix + name] = checksum
        if len(names) != len(set(names)) or set(names) != set(checksums) | {checksum_file}:
            raise ValueError("동봉 파일과 내부 체크섬 목록이 다릅니다.")
        for name, expected in checksums.items():
            with z.open(name) as stream:
                if hash_stream(stream) != expected:
                    raise ValueError(f"동봉 파일의 지문이 다릅니다. {name}")
    return len(checksums)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip", type=Path, help="내려받은 플레이용 ZIP")
    args = parser.parse_args()
    try:
        count = verify(args.zip)
    except (OSError, BadZipFile, KeyError, ValueError) as error:
        parser.exit(1, f"검사 실패 · {error}\n")
    print(f"배포 ZIP과 동봉 파일 {count}개의 SHA-256이 일치합니다.")


if __name__ == "__main__":
    main()
