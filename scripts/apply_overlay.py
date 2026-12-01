#!/usr/bin/env python3
"""Apply the Femboygram overlay to a pinned AyuGramDesktop checkout.

Usage:

    python scripts/apply_overlay.py --root /path/to/AyuGramDesktop

The upstream checkout is never committed to this repository: CI clones the
pinned tag, then this script rewrites the branding, copies the generated
icons and applies the small behavioural patches (no remote badges, no
donations, no registration-date lookup, bundled language mirror).
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ASSETS = REPO / "assets" / "icons"

PINNED_TAG = "v7.2.9"
PINNED_COMMIT = "d4b7546e77f93ac4c9bb53a3fcf7e9ffbbecf1b5"

GUID = "7E2A9C4B-3D1F-4B8E-9A6C-5F0D2B7E8A13"

# Order matters: longer tokens first.
BRAND_TOKENS = [
    ("AyuGram Desktop", "Femboygram Desktop"),
    ("AyuGram for Windows", "Femboygram for Windows"),
    ("AyuGram", "Femboygram"),
    ("exteraGram", "Femboygram"),
    ("ExteraGram", "Femboygram"),
    ("exteraless", "Femboygram"),
    ("NagramX", "Femboygram"),
    ("Nagram", "Femboygram"),
    ("Swiftgram", "Femboygram"),
]

# Lines that carry the original authorship / license. They are not rendered
# anywhere and must keep the original attribution.
SKIP_LINE_MARKERS = (
    "Copyright",
    "source code of",
    "credit the original author",
    "respectful",
)

TEXT_SUFFIXES = {
    ".bat", ".c", ".cc", ".cmake", ".conf", ".cpp", ".css", ".desktop",
    ".entitlements", ".h", ".hpp", ".html", ".in", ".iss", ".js", ".json",
    ".md", ".plist", ".py", ".qrc", ".rc", ".sh", ".strings", ".svg",
    ".txt", ".xml", ".yml", ".yaml",
}
SKIP_DIRS = {".git", "Libraries", "ThirdParty", "out"}
SKIP_NAMES = {"LEGAL", "LICENSE", "COPYING", "COPYING.LESSER"}

ICON_COPIES = [
    ("icon16.png", "icon16.png"),
    ("icon16@2x.png", "icon16@2x.png"),
    ("icon32.png", "icon32.png"),
    ("icon32@2x.png", "icon32@2x.png"),
    ("icon48.png", "icon48.png"),
    ("icon48@2x.png", "icon48@2x.png"),
    ("icon64.png", "icon64.png"),
    ("icon64@2x.png", "icon64@2x.png"),
    ("icon128.png", "icon128.png"),
    ("icon128@2x.png", "icon128@2x.png"),
    ("icon256.png", "icon256.png"),
    ("icon256@2x.png", "icon256@2x.png"),
    ("icon512.png", "icon512.png"),
    ("icon512@2x.png", "icon512@2x.png"),
    ("icon256.ico", "icon256.ico"),
    ("icon_round512@2x.png", "icon_round512@2x.png"),
    ("logo_256.png", "logo_256.png"),
    ("logo_256_no_margin.png", "logo_256_no_margin.png"),
    ("iconbig_green.png", "iconbig_green.png"),
]

PRESETS = [
    "default", "alt", "discord", "spotify", "extera", "nothing",
    "bard", "yaplus", "win95", "chibi", "chibi2", "extera2",
]


class OverlayError(RuntimeError):
    pass


def fail(message: str) -> None:
    raise OverlayError(message)


class TextFile:
    """A UTF-8 text file that remembers whether it used CRLF."""

    def __init__(self, path: Path):
        self.path = path
        raw = path.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf"):
            raw = raw[3:]
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as error:
            fail(f"{path}: not valid UTF-8 ({error})")
        self.crlf = "\r\n" in text and "\n" in text.replace("\r\n", "")
        self.text = text.replace("\r\n", "\n")
        self.changed = False

    def save(self) -> None:
        if not self.changed:
            return
        text = self.text.replace("\n", "\r\n") if self.crlf else self.text
        self.path.write_bytes(text.encode("utf-8"))
        self.changed = False

    def replace_once(self, old: str, new: str, label: str) -> None:
        if old in self.text:
            if self.text.count(old) != 1:
                fail(f"{label}: anchor is not unique in {self.path}")
            self.text = self.text.replace(old, new, 1)
            self.changed = True
        elif new not in self.text:
            fail(f"{label}: anchor not found in {self.path}")

    def replace_all(self, old: str, new: str, label: str) -> None:
        if old in self.text:
            self.text = self.text.replace(old, new)
            self.changed = True
        elif new not in self.text:
            fail(f"{label}: no '{old}' in {self.path}")

    def replace_regex(self, pattern: str, new: str, label: str,
                      already: str | None = None) -> None:
        if already and already in self.text:
            return
        updated, count = re.subn(pattern, new, self.text, count=1, flags=re.S)
        if count != 1:
            fail(f"{label}: regex did not match in {self.path}")
        self.text = updated
        self.changed = True


def open_text(root: Path, relative: str) -> TextFile:
    path = root / relative
    if not path.is_file():
        fail(f"missing upstream file: {relative}")
    return TextFile(path)


def patch_version(root: Path) -> None:
    f = open_text(root, "Telegram/SourceFiles/core/version.h")
    f.replace_once(
        'constexpr auto AppId = "{53F49750-6209-4FBF-9CA8-7A333C87D666}"_cs;',
        f'constexpr auto AppId = "{{{GUID}}}"_cs;',
        "version AppId",
    )
    f.save()


def patch_urls(root: Path) -> None:
    edits = [
        (
            "Telegram/SourceFiles/core/application.cpp",
            'u"https://github.com/AyuGram/AyuGramDesktop/releases"_q',
            'u"https://github.com/Gahaglet/FemboygramDesktop/releases"_q',
        ),
        (
            "Telegram/SourceFiles/core/crash_report_window.cpp",
            'u"https://github.com/AyuGram/AyuGramDesktop"_q',
            'u"https://github.com/Gahaglet/FemboygramDesktop"_q',
        ),
        (
            "Telegram/SourceFiles/core/update_checker.cpp",
            'return "https://t.me/AyuGramReleases";',
            'return "https://t.me/femboygram149";',
        ),
        (
            "Telegram/SourceFiles/history/history_item_helpers.cpp",
            'const auto siteLink = u"https://t.me/AyuGramReleases"_q;',
            'const auto siteLink = u"https://t.me/femboygram149"_q;',
        ),
        (
            "Telegram/SourceFiles/window/window_main_menu.cpp",
            'u"https://ayugram.one"_q',
            'u"https://github.com/Gahaglet/FemboygramDesktop"_q',
        ),
    ]
    for relative, old, new in edits:
        f = open_text(root, relative)
        f.replace_once(old, new, f"url in {relative}")
        f.save()

    about = open_text(root, "Telegram/SourceFiles/boxes/about_box.cpp")
    about.replace_once(
        '"https://github.com/AyuGram/AyuGramDesktop/blob/dev/LICENSE"',
        '"https://github.com/Gahaglet/FemboygramDesktop/blob/main/LICENSE"',
        "about LICENSE url",
    )
    about.replace_once(
        '"https://github.com/AyuGram/AyuGramDesktop"',
        '"https://github.com/Gahaglet/FemboygramDesktop"',
        "about repo url",
    )
    about.replace_once(
        'rpl::single(QString("@AyuGramReleases"))',
        'rpl::single(QString("@femboygram149"))',
        "about channel label",
    )
    about.replace_once(
        '.usernameOrId = QString("ayugramreleases"),',
        '.usernameOrId = QString("femboygram149"),',
        "about channel id",
    )
    about.save()

    lang = open_text(root, "Telegram/SourceFiles/ayu/ayu_lang.cpp")
    lang.replace_all(
        "https://cdn.jsdelivr.net/gh/AyuGram/Languages@l10n_main/values/langs/%1/Shared.json",
        "https://cdn.jsdelivr.net/gh/Gahaglet/FemboygramDesktop@main/langs/%1/Shared.json",
        "language mirror url",
    )
    lang.save()


def patch_settings_links(root: Path) -> None:
    f = open_text(root, "Telegram/SourceFiles/ayu/ui/settings/settings_main.cpp")
    if "ayu/github" not in f.text:
        new_function = '''void BuildLinks(SectionBuilder &builder) {
\tbuilder.addSkip();
\tbuilder.addDivider();
\tbuilder.addSkip();

\tbuilder.addSubsectionTitle(tr::ayu_LinksHeader());

\tconst auto controller = builder.controller();

\tbuilder.addButton({
\t\t.id = u"ayu/channel"_q,
\t\t.title = tr::ayu_LinksChannel(),
\t\t.icon = { &st::menuIconChannel },
\t\t.label = rpl::single(QString("@femboygram149")),
\t\t.onClick = [=] {
\t\t\tcontroller->showPeerByLink(Window::PeerByLinkInfo{
\t\t\t\t.usernameOrId = QString("femboygram149"),
\t\t\t});
\t\t},
\t});
\tbuilder.addButton({
\t\t.id = u"ayu/developer"_q,
\t\t.title = rpl::single(QString("Developer")),
\t\t.icon = { &st::menuIconChats },
\t\t.label = rpl::single(QString("@Maimai_Ogsell")),
\t\t.onClick = [=] {
\t\t\tcontroller->showPeerByLink(Window::PeerByLinkInfo{
\t\t\t\t.usernameOrId = QString("Maimai_Ogsell"),
\t\t\t});
\t\t},
\t});
\tbuilder.addButton({
\t\t.id = u"ayu/github"_q,
\t\t.title = rpl::single(QString("GitHub")),
\t\t.icon = { &st::menuIconIpAddress },
\t\t.label = rpl::single(QString("Gahaglet/FemboygramDesktop")),
\t\t.onClick = [=] {
\t\t\tQDesktopServices::openUrl(
\t\t\t\tQString("https://github.com/Gahaglet/FemboygramDesktop"));
\t\t},
\t});

\tbuilder.addSkip();
}

const auto kMeta'''
        f.replace_regex(
            r"void BuildLinks\(SectionBuilder &builder\) \{.*?\n\}\n\nconst auto kMeta",
            new_function,
            "settings links block",
        )
    f.save()

    other = open_text(root, "Telegram/SourceFiles/ayu/ui/settings/settings_other.cpp")
    other.replace_once(
        "\tBuildDonations(builder);\n",
        "\t// Donations are not part of Femboygram.\n",
        "donations call",
    )
    other.replace_once(
        "void BuildDonations(SectionBuilder &builder) {",
        "[[maybe_unused]] void BuildDonations(SectionBuilder &builder) {",
        "donations function attribute",
    )
    other.save()


def patch_ayu_runtime(root: Path) -> None:
    infra = open_text(root, "Telegram/SourceFiles/ayu/ayu_infra.cpp")
    infra.replace_once(
        "\tRCManager::getInstance().start();",
        "\t// Remote configuration and inherited badges are disabled.",
        "rc manager start",
    )
    infra.save()

    rc = open_text(root, "Telegram/SourceFiles/ayu/utils/rc_manager.cpp")
    rc.replace_regex(
        r"std::unordered_set<ID> default_developers = \{.*?\n\};",
        "std::unordered_set<ID> default_developers = {};",
        "default developers",
        already="std::unordered_set<ID> default_developers = {};",
    )
    rc.replace_regex(
        r"std::unordered_set<ID> default_channels = \{.*?\n\};",
        "std::unordered_set<ID> default_channels = {};",
        "default channels",
        already="std::unordered_set<ID> default_channels = {};",
    )
    rc.save()

    header = open_text(root, "Telegram/SourceFiles/ayu/utils/rc_manager.h")
    header.replace_once(
        'QString _donateUsername = QString("@ayugramOwner");',
        "QString _donateUsername;",
        "donate username",
    )
    header.save()

    profile = open_text(root, "Telegram/SourceFiles/info/profile/info_profile_actions.cpp")
    profile.replace_once(
        """\t\tconst auto &fitLabelToButton) {
\tif (peer->isBot() || peer->isServiceUser()) {""",
        """\t\tconst auto &fitLabelToButton) {
\t// Femboygram does not look up registration dates or creation bots.
\treturn;
\tif (peer->isBot() || peer->isServiceUser()) {""",
        "registration date button",
    )
    profile.save()

    picker = open_text(root, "Telegram/SourceFiles/ayu/ui/components/icon_picker.cpp")
    picker.replace_regex(
        r"const QVector<QString> icons\{.*?\n\};",
        "const QVector<QString> icons{\n\tAyuAssets::DEFAULT_ICON,\n};",
        "icon picker presets",
        already="const QVector<QString> icons{\n\tAyuAssets::DEFAULT_ICON,\n};",
    )
    picker.save()

    for relative in (
        "Telegram/SourceFiles/ayu/ui/components/avatar_corners_preview.cpp",
        "Telegram/SourceFiles/ayu/ui/components/message_preview.cpp",
    ):
        f = open_text(root, relative)
        f.replace_all('"AyuGram Releases"', '"Femboygram"', f"preview name in {relative}")
        if '"AyuGramReleases"' in f.text:
            f.replace_all(
                '"AyuGramReleases"',
                '"femboygram149"',
                f"preview peer in {relative}",
            )
        f.save()


def patch_windows(root: Path) -> None:
    launcher = open_text(root, "Telegram/SourceFiles/core/launcher.cpp")
    launcher.replace_all(
        "TelegramForcePortable",
        "FemboygramForcePortable",
        "portable marker",
    )
    launcher.save()

    for relative in (
        "Telegram/Resources/winrc/Telegram.rc",
        "Telegram/Resources/winrc/Updater.rc",
    ):
        f = open_text(root, relative)
        f.replace_once(
            'VALUE "CompanyName", "Radolyn Labs"',
            'VALUE "CompanyName", "Femboygram"',
            f"company in {relative}",
        )
        f.save()


def patch_setup(root: Path) -> None:
    f = open_text(root, "Telegram/build/setup.iss")
    f.replace_once(
        '#define MyAppPublisher "Radolyn Labs"',
        '#define MyAppPublisher "Femboygram"',
        "setup publisher",
    )
    f.replace_once(
        '#define MyAppURL "https://github.com/AyuGram"',
        '#define MyAppURL "https://github.com/Gahaglet/FemboygramDesktop"',
        "setup url",
    )
    f.replace_once(
        '#define MyAppId "53F49750-6209-4FBF-9CA8-7A333C87D666"',
        f'#define MyAppId "{GUID}"',
        "setup app id",
    )
    f.replace_once(
        "UninstallDisplayIcon={app}\\Telegram.exe",
        "UninstallDisplayIcon={app}\\Femboygram.exe",
        "setup uninstall icon",
    )
    f.replace_once("SignTool=sha256\n", "", "setup signtool")
    f.replace_once(
        'Source: "{#ReleasePath}\\Telegram.exe"; DestDir: "{app}"; Flags: ignoreversion',
        'Source: "{#ReleasePath}\\Femboygram.exe"; DestDir: "{app}"; Flags: ignoreversion',
        "setup main exe",
    )
    f.replace_once(
        'Source: "{#ReleasePath}\\Updater.exe"; DestDir: "{app}"; Flags: ignoreversion\n',
        "",
        "setup updater",
    )
    f.replace_once(
        '#if MyBuildTarget != "winarm"\n'
        'Source: "{#ReleasePath}\\{#ModulesFolder}\\d3d\\d3dcompiler_47.dll"; '
        'DestDir: "{app}\\{#ModulesFolder}\\d3d"; Flags: ignoreversion\n'
        "#endif\n",
        "; d3dcompiler_47.dll is provided by Windows 10 and newer.\n",
        "setup d3d block",
    )
    f.replace_all('"ayusetup-arm64."', '"femboygram-setup-arm64."', "setup arm name")
    f.replace_all('"ayusetup-x64."', '"femboygram-setup-x64."', "setup x64 name")
    f.replace_all('"ayusetup."', '"femboygram-setup."', "setup x86 name")
    f.save()


def patch_cmake(root: Path) -> None:
    f = open_text(root, "Telegram/CMakeLists.txt")
    f.replace_once(
        'set(bundle_identifier "one.ayugram.AyuGramDesktop$<$<CONFIG:Debug>:Debug>")',
        'set(bundle_identifier "one.femboygram.FemboygramDesktop$<$<CONFIG:Debug>:Debug>")',
        "bundle identifier debug",
    )
    f.replace_once(
        'set(bundle_identifier "one.ayugram.AyuGramDesktop")',
        'set(bundle_identifier "one.femboygram.FemboygramDesktop")',
        "bundle identifier",
    )
    # Packer builds update packages and, on Windows, links LzmaCompress from
    # external_lzma. That library is not linked when autoupdate is disabled,
    # so the target would fail to link. Femboygram ships without Packer.
    f.replace_once(
        "    if (DESKTOP_APP_SPECIAL_TARGET)\n"
        "        add_executable(Packer)\n"
        "        init_target(Packer)\n"
        "\n"
        "        add_dependencies(Telegram Packer)",
        "    # Femboygram: disabled, see scripts/apply_overlay.py.\n"
        "    if (FALSE) # DESKTOP_APP_SPECIAL_TARGET\n"
        "        add_executable(Packer)\n"
        "        init_target(Packer)\n"
        "\n"
        "        add_dependencies(Telegram Packer)",
        "packer target",
    )
    f.save()


def patch_prepare(root: Path) -> None:
    f = open_text(root, "Telegram/build/prepare/prepare.py")
    f.replace_all(
        "-debug-and-release",
        "-release",
        "Qt release-only build",
    )
    # MSYS2 dropped mingw-w64-x86_64-diffutils from the mingw64 repository
    # (it now exists only for ucrt64/clang64). The msys diffutils package
    # provides the same tools and is always available.
    f.replace_once(
        "        mingw-w64-x86_64-diffutils ^\n"
        "        mingw-w64-x86_64-gperf ^\n",
        "        diffutils ^\n"
        "        mingw-w64-x86_64-gperf ^\n",
        "msys64 diffutils package",
    )
    if "stages = [s for s in stages if s['name'] not in ('breakpad', 'stackwalk')]" not in f.text:
        f.replace_once(
            "def runStages():\n    onlyStages = []",
            "def runStages():\n"
            "    global stages\n"
            "    if win:\n"
            "        # Femboygram disables crash reporting, so breakpad and its\n"
            "        # dump_syms utility (the only ATL user) are not needed.\n"
            "        stages = [\n"
            "            s for s in stages\n"
            "            if s['name'] not in ('breakpad', 'stackwalk')\n"
            "        ]\n"
            "    onlyStages = []",
            "prepare stage filter",
        )
    f.save()


def patch_ayu_strings(root: Path) -> None:
    f = open_text(root, "Telegram/Resources/langs/lang.strings")
    edits = [
        (
            '"ayu_SettingsWatermark" = "AyuGram is developed and maintained by Radolyn Labs.";',
            '"ayu_SettingsWatermark" = "Femboygram is a community build maintained by the Femboygram team.";',
        ),
        (
            '"ayu_SettingsDescription" = "Telegram Desktop fork focused on customization and ToS-breaking features.";',
            '"ayu_SettingsDescription" = "Femboygram is a Telegram Desktop fork focused on customization and privacy features.";',
        ),
        (
            '"ayu_FirstLaunchAlert" = "AyuGram is **free** software and should only be obtained from our **official sources**. You assume **full responsibility** for using this application with your account.";',
            '"ayu_FirstLaunchAlert" = "Femboygram is **free** software. Download it only from the official **GitHub** or **@femboygram149** channel. You assume **full responsibility** for using this application with your account.";',
        ),
        (
            '"ayu_ExteraChatsAlert" = "Don\'t ask questions related to **AyuGram** in **exteraGram** chats. If you need help, ask in the official **AyuGram** chat.";',
            '"ayu_ExteraChatsAlert" = "For help with Femboygram, ask in the official **@femboygram149** channel.";',
        ),
        (
            '"ayu_PluginsNotAvailable" = "Plugins are not supported by AyuGram Desktop yet.";',
            '"ayu_PluginsNotAvailable" = "Plugins are not supported by the desktop version of Femboygram yet.";',
        ),
        (
            '"ayu_IntroAbout" = "Welcome to the AyuGram Desktop.\\nMake Telegram your own.";',
            '"ayu_IntroAbout" = "Welcome to Femboygram.\\nMake Telegram your own.";',
        ),
        ('"ayu_IconExtera" = "extera";', '"ayu_IconExtera" = "Femboygram";'),
        ('"ayu_IconAyuTyan" = "AyuTyan";', '"ayu_IconAyuTyan" = "Femboygram";'),
    ]
    for old, new in edits:
        f.replace_once(old, new, f"lang string {old[:40]}")
    f.save()


def patch_qrc(root: Path) -> None:
    path = root / "Telegram/Resources/qrc/ayu/ayu.qrc"
    f = TextFile(path)
    if "art/ayu/default/app.png" not in f.text:
        updated, count = re.subn(
            r'(<file alias="art/ayu/([a-z0-9]+)/app\.svg">[^<]*</file>)',
            r'\1\n        <file alias="art/ayu/\2/app.png">../../art/ayu/\2/app.png</file>',
            f.text,
        )
        if count != 9:
            fail(f"ayu.qrc: expected 9 svg entries, found {count}")
        f.text = updated
        f.changed = True
    f.save()


def copy_assets(root: Path) -> None:
    art = root / "Telegram/Resources/art"
    for source_name, target_name in ICON_COPIES:
        source = ASSETS / source_name
        if not source.is_file():
            fail(f"missing generated asset: {source}")
        (art / target_name).write_bytes(source.read_bytes())

    for preset in PRESETS:
        source_directory = ASSETS / "ayu" / preset
        target_directory = art / "ayu" / preset
        if not target_directory.is_dir():
            fail(f"missing upstream icon preset: {preset}")
        for name in ("app.png", "app_icon.ico"):
            source = source_directory / name
            if not source.is_file():
                fail(f"missing generated preset asset: {source}")
            (target_directory / name).write_bytes(source.read_bytes())


def apply_generic_branding(root: Path) -> None:
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if path.name in SKIP_NAMES:
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        try:
            f = TextFile(path)
        except OverlayError:
            continue
        lines = f.text.split("\n")
        changed = False
        for index, line in enumerate(lines):
            if any(marker in line for marker in SKIP_LINE_MARKERS):
                continue
            updated = line
            for old, new in BRAND_TOKENS:
                updated = updated.replace(old, new)
            if updated != line:
                lines[index] = updated
                changed = True
        if changed:
            f.text = "\n".join(lines)
            f.changed = True
            f.save()


def verify(root: Path) -> None:
    forbidden_anywhere = ("exteraless", "NagramX", "Nagram", "Swiftgram")
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        if path.name in SKIP_NAMES:
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for token in forbidden_anywhere:
            if token in text:
                fail(f"forbidden token '{token}' remains in {path.relative_to(root)}")

    def without_comments(text: str) -> str:
        kept = []
        for line in text.splitlines():
            stripped = line.lstrip()
            if stripped.startswith(("//", "/*", "*", "<!--", "REM ", "rem ")):
                continue
            kept.append(line)
        return "\n".join(kept)

    visible_checks = {
        "Telegram/SourceFiles/core/version.h": ("AyuGram",),
        "Telegram/build/setup.iss": ("AyuGram", "Radolyn", "ayusetup", "SignTool", "Updater.exe"),
        "Telegram/Resources/winrc/Telegram.rc": ("AyuGram", "Radolyn"),
        "Telegram/Resources/winrc/Updater.rc": ("AyuGram", "Radolyn"),
        "Telegram/SourceFiles/ayu/ui/settings/settings_main.cpp": ("AyuGram", "ayugram"),
        "Telegram/SourceFiles/boxes/about_box.cpp": ("AyuGram", "ayugram"),
        "Telegram/SourceFiles/window/window_main_menu.cpp": ("ayugram.one",),
        "Telegram/SourceFiles/ayu/ayu_lang.cpp": ("AyuGram/Languages",),
    }
    for relative, tokens in visible_checks.items():
        text = without_comments((root / relative).read_text(encoding="utf-8"))
        for token in tokens:
            if token in text:
                fail(f"visible token '{token}' remains in {relative}")

    strings = (root / "Telegram/Resources/langs/lang.strings").read_text(encoding="utf-8")
    for line in strings.splitlines():
        if "=" not in line or not line.lstrip().startswith('"'):
            continue
        value = line.split("=", 1)[1]
        for token in ("AyuGram", "AyuTyan", "extera", "Extera", "Radolyn"):
            if token in value:
                fail(f"language string still mentions '{token}': {line.strip()[:120]}")

    # Source string literals are the broadest net for user-visible branding.
    literal = re.compile(r'"[^"\n]*(AyuGram|exteraGram|exteraless|NagramX|Nagram|Swiftgram)[^"\n]*"')
    for path in (root / "Telegram/SourceFiles").rglob("*"):
        if not path.is_file() or path.suffix not in (".cpp", ".h"):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        match = literal.search(text)
        if match:
            fail(f"brand token in source literal: {path.relative_to(root)}: {match.group(0)[:120]}")


def check_checkout(root: Path) -> None:
    if not (root / "Telegram/SourceFiles/core/version.h").is_file():
        fail(f"{root} does not look like an AyuGramDesktop checkout")
    git_dir = root / ".git"
    if git_dir.exists():
        import subprocess
        try:
            head = subprocess.check_output(
                ["git", "-C", str(root), "rev-parse", "HEAD"],
                text=True,
            ).strip()
        except (OSError, subprocess.CalledProcessError):
            return
        if head != PINNED_COMMIT:
            fail(f"checkout is {head}, expected {PINNED_COMMIT} ({PINNED_TAG})")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--no-verify", action="store_true")
    args = parser.parse_args()

    root = args.root.resolve()
    check_checkout(root)

    patch_version(root)
    patch_urls(root)
    patch_settings_links(root)
    patch_ayu_runtime(root)
    patch_windows(root)
    patch_setup(root)
    patch_cmake(root)
    patch_prepare(root)
    patch_ayu_strings(root)
    patch_qrc(root)
    copy_assets(root)
    apply_generic_branding(root)

    if not args.no_verify:
        verify(root)

    (root / ".femboygram-overlay").write_text(
        f"overlay=v1\nupstream={PINNED_TAG}\ncommit={PINNED_COMMIT}\n",
        encoding="utf-8",
    )
    print("Femboygram overlay applied successfully.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except OverlayError as error:
        print(f"overlay error: {error}", file=sys.stderr)
        raise SystemExit(1)
