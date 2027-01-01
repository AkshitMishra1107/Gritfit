"""Check that the phone release actually contains the standalone app."""
from argparse import ArgumentParser
from io import BytesIO
from hashlib import sha256
from pathlib import Path
import re
from zipfile import ZipFile, is_zipfile


ROOT = Path(__file__).resolve().parents[1]


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def verify(path, coach_origin=None):
    with ZipFile(path) as apk:
        require(apk.testzip() is None, "Damaged APK archive")
        names = set(apk.namelist())
        dex = b"".join(apk.read(name) for name in names if re.fullmatch(r"classes\d*\.dex", name))
        if coach_origin:
            require(re.fullmatch(r"https://[a-z0-9-]+\.[a-z0-9-]+\.workers\.dev", coach_origin) is not None,
                    "Invalid managed coach origin")
            require(coach_origin.encode("ascii") in dex, "Managed coach origin is missing from phone code")
        for component in ("GnaniAssistant", "GnaniSecrets", "GnaniSettingsActivity", "GnaniRecorder", "GnaniPlayback", "ManagedCoachTransport", "NativeReadiness"):
            require(f"Lin/gritfit/companion/{component};".encode() in dex,
                    f"Missing native coach component: {component}")
        require(b"InstrumentedTest" not in dex and b"gritfit-no-network-fixture" not in dex,
                "Instrumentation tests must not ship in the phone release")
        require(not any("gnani-live-synthetic" in name for name in names),
                "Synthetic acceptance audio must not ship in the phone release")
        require(re.search(rb"vach_[A-Za-z0-9_]{40,}", dex) is None,
                "Possible embedded provider credential in phone code")
        web = ["index.html", "app.js", "android.js", "app-v4.js", "app-v8.js", "v4.css", "v8.css", "coach-scene.css", "privacy.html", "terms.html", "assets/coach-bumi-walk-v1.png", "assets/activity-photos.png", "assets/editorial-activity-photos.png"]
        web.extend(f"assets/coach-{coach}.png" for coach in ("bumi", "nori", "pip"))
        web.extend(("assets/Inter-Latin.woff2", "assets/Inter-OFL.txt"))
        for relative in web:
            actual = apk.read("assets/" + relative)
            expected = (ROOT / "web" / relative).read_bytes()
            if relative.endswith(".js"):
                require(actual.startswith(b"// Source SHA256 " + sha256(expected).hexdigest().encode()), f"Stale compiled script: {relative}")
            else:
                require(actual == expected, f"Stale web asset: {relative}")
        for arch in ("arm64-v8a", "armeabi-v7a"):
            require(f"lib/{arch}/libpython3.11.so" in names, f"Missing offline runtime: {arch}")
        bundled = set()
        for name in names:
            if not name.startswith("assets/chaquopy/"):
                continue
            data = BytesIO(apk.read(name))
            if is_zipfile(data):
                with ZipFile(data) as archive:
                    bundled.update(archive.namelist())
        for module in ("offline_api", "commitment_v4", "routines_v8", "domain"):
            require(any(p.startswith(f"backend/{module}.py") for p in bundled),
                    f"Missing phone module: {module}")
        require(any("tzdata/zoneinfo/Asia/Kolkata" in p for p in bundled), "No Indian time zone data")
        for name in names | bundled:
            require(not name.lower().endswith((".p12", ".jks", ".env", ".keystore", ".sqlite", "password.txt")),
                    f"Private file in APK: {name}")
        models = sorted(n for n in names if n.endswith("tflite"))
        require("assets/efficientnet_lite0.tflite" in models, "Missing equipment classifier")
        require(any("mlkit_label" in n for n in models) and any("mlkit_pose" in n for n in models),
                "Check bundled image labeling and pose detection models")
        print("Phone UI, three coaches, both ARM runtimes, local rules and time zones verified.")
        print("Native Gnani components verified; no live-test classes, synthetic acceptance audio or embedded Gnani key in phone code.")
        print("Model assets:", ", ".join(models))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=Path)
    parser.add_argument("--coach-origin", help="Require the public managed relay origin in the APK")
    args = parser.parse_args()
    verify(args.apk, args.coach_origin)
