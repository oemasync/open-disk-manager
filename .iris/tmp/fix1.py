import pathlib
def rep(path, old, new, cnt=1):
    p=pathlib.Path(path); t=p.read_text()
    assert t.count(old)>=cnt, f"{path}: not found: {old[:80]!r} count={t.count(old)}"
    t=t.replace(old,new,cnt); p.write_text(t); print("OK",path,old[:50].replace('\n',' '))

p=pathlib.Path("Dockerfile"); t=p.read_text()
t=t.replace("cmake g++ ninja-build libblkid-dev \\","cmake g++ libblkid-dev ninja-build \\")
t=t.replace("cryptsetup dislocker efibootmgr chntpw testdisk openssl \\",
            "chntpw cryptsetup dislocker efibootmgr openssl testdisk \\")
old_tail='ENTRYPOINT ["opm"]'
assert old_tail in t
t=t.replace(old_tail,
"""# Run as an unprivileged user. Real partition work still needs device
# access passed in at run time (e.g. --device=/dev/sda, or --privileged
# together with the host device group); the image itself no longer runs
# arbitrary processes as root.
RUN groupadd --system opm && useradd --system --gid opm --home-dir /nonexistent --no-create-home opm
USER opm

""" + old_tail)
p.write_text(t); print("Dockerfile done")

rep("scripts/autostar.py",
"""def _api_request(method: str, url: str, token: str, timeout: float = 5.0):
    req = urllib.request.Request(url, method=method)""",
"""def _api_request(method: str, url: str, token: str, timeout: float = 5.0):
    # Only ever talk to the GitHub API over https. Rejecting anything else
    # (notably file://, which urllib would happily open) keeps a tainted
    # URL from turning into an arbitrary local-file read.
    if not url.startswith("https://"):
        raise ValueError("refusing non-https URL")
    req = urllib.request.Request(url, method=method)""")

rep("src/cli/commands.cpp","if (suffix) num = num.substr(0, num.size() - 1);",
    "if (suffix) num.pop_back();")
rep("src/core/boot.cpp","if (semi != std::string::npos) raw = raw.substr(0, semi);",
    "if (semi != std::string::npos) raw.resize(semi);")
rep("src/core/boot.cpp","if (vol_label.size() > 32) vol_label = vol_label.substr(0, 32);",
    "if (vol_label.size() > 32) vol_label.resize(32);")
rep("src/core/convert_fs.cpp","if (lbl.size() > 32) lbl = lbl.substr(0, 32);",
    "if (lbl.size() > 32) lbl.resize(32);")
rep("src/core/lvm.cpp","if (nul != std::string::npos) vg_name = vg_name.substr(0, nul);",
    "if (nul != std::string::npos) vg_name.resize(nul);")

rep("src/core/convert_fs.cpp",
"""        if (o < 0) {
            int64_t all = -1;
            for (int i = 1; i < 8; i++) {
                if ((o >> (8 * i)) != all) olen = i + 1;
            }
        } else {""",
"""        if (o < 0) {
            // Shift the unsigned bit pattern instead of a negative signed
            // value (right-shifting a negative is implementation-defined).
            const auto u = static_cast<uint64_t>(o);
            uint64_t all = ~uint64_t{0};
            for (int i = 1; i < 8; i++) {
                if ((u >> (8 * i)) != all) olen = i + 1;
            }
        } else {""")

rep("src/core/boot.cpp",
"""        if (name.find("loop") == 0 || name.find("ram") == 0 ||
            name.find("dm-") == 0) {""",
"""        if (utils::startsWith(name, "loop") || utils::startsWith(name, "ram") ||
            utils::startsWith(name, "dm-")) {""")

rep("src/core/disk_io.cpp",
"""            if (name.find("sd") == 0 || name.find("nvme") == 0 ||
                name.find("vd") == 0 || name.find("hd") == 0) {""",
"""            if (utils::startsWith(name, "sd") || utils::startsWith(name, "nvme") ||
                utils::startsWith(name, "vd") || utils::startsWith(name, "hd")) {""")

for f in ["src/core/lvm.cpp","src/core/raid.cpp"]:
    rep(f,'#include "opm/disk_io.hpp"','#include "opm/disk_io.hpp"\n#include "opm/utils.hpp"')
rep("src/core/platform.cpp",'#include "opm/platform.hpp"',
    '#include "opm/platform.hpp"\n#include "opm/utils.hpp"')

rep("src/core/lvm.cpp",
"""        if (name.find("loop") == 0 || name.find("ram") == 0 ||
            name.find("dm-") == 0 || name.find("md") == 0) {""",
"""        if (utils::startsWith(name, "loop") || utils::startsWith(name, "ram") ||
            utils::startsWith(name, "dm-") || utils::startsWith(name, "md")) {""")
rep("src/core/platform.cpp",'if (line.find("MemTotal:") == 0) {','if (utils::startsWith(line, "MemTotal:")) {')
rep("src/core/platform.cpp",'if (line.find("processor") == 0) info.cpu_count++;','if (utils::startsWith(line, "processor")) info.cpu_count++;')
rep("src/core/raid.cpp",'if (word.find("raid") == 0) {','if (utils::startsWith(word, "raid")) {')
rep("src/core/raid.cpp",
"""            if (name.find("loop") == 0 || name.find("ram") == 0 ||
                name.find("dm-") == 0 || name.find("md") == 0) {""",
"""            if (utils::startsWith(name, "loop") || utils::startsWith(name, "ram") ||
                utils::startsWith(name, "dm-") || utils::startsWith(name, "md")) {""")
print("ALL DONE")
