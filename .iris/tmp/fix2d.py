import pathlib, re

def rep(path, old, new, cnt=1):
    p = pathlib.Path(path); t = p.read_text()
    n = t.count(old)
    assert n >= cnt, f"{path}: count {n} < {cnt}: {old[:90]!r}"
    p.write_text(t.replace(old, new, cnt)); print("OK", path, old[:45].replace("\n"," "))

def repall(path, old, new):
    p = pathlib.Path(path); t = p.read_text()
    n = t.count(old)
    assert n >= 1, f"{path}: not found {old[:90]!r}"
    p.write_text(t.replace(old, new)); print(f"OK x{n}", path, old[:45].replace("\n"," "))

# ---------- operation.cpp find_if ----------
rep("src/core/operation.cpp",
"""    uint64_t end_sector = start_sector_ + size_sectors_ - 1;
    for (const auto& part : table.getPartitions()) {
        if ((start_sector_ >= part.startSector() && start_sector_ <= part.endSector()) ||
            (end_sector >= part.startSector() && end_sector <= part.endSector()) ||
            (start_sector_ < part.startSector() && end_sector > part.endSector())) {
            return Result::error("Partition overlaps with existing partition " + 
                               std::to_string(part.number()));
        }
    }""",
"""    uint64_t end_sector = start_sector_ + size_sectors_ - 1;
    auto parts = table.getPartitions();
    auto overlap = std::find_if(parts.begin(), parts.end(), [&](const Partition& part) {
        return (start_sector_ >= part.startSector() && start_sector_ <= part.endSector()) ||
               (end_sector >= part.startSector() && end_sector <= part.endSector()) ||
               (start_sector_ < part.startSector() && end_sector > part.endSector());
    });
    if (overlap != parts.end()) {
        return Result::error("Partition overlaps with existing partition " + 
                           std::to_string(overlap->number()));
    }""")
if "#include <algorithm>" not in pathlib.Path("src/core/operation.cpp").read_text():
    rep("src/core/operation.cpp", "#include <sstream>", "#include <algorithm>\n#include <sstream>")

# ---------- platform.cpp replace_if (Windows-only bodies; keep portable) ----------
rep("src/core/platform.cpp",
"""    std::string result = path;
    for (auto& c : result) { if (c == '/') c = '\\\\'; }
    return result;""",
"""    std::string result = path;
    std::replace_if(result.begin(), result.end(),
                    [](char c) { return c == '/'; }, '\\\\');
    return result;""")
rep("src/core/platform.cpp",
"""    std::string result = path;
    for (auto& c : result) { if (c == '\\\\') c = '/'; }
    return result;""",
"""    std::string result = path;
    std::replace_if(result.begin(), result.end(),
                    [](char c) { return c == '\\\\'; }, '/');
    return result;""")
if "#include <algorithm>" not in pathlib.Path("src/core/platform.cpp").read_text():
    rep("src/core/platform.cpp", "#include <cstdlib>", "#include <algorithm>\n#include <cstdlib>")

# ---------- raid.cpp ----------
rep("src/core/raid.cpp",
"""                bool known = false;
                for (const auto& a : arrays) {
                    if (a.components.empty()) continue;
                    for (const auto& c : a.components) {
                        if (c.device_path == dev) { known = true; break; }
                    }
                    if (known) break;
                }""",
"""                bool known = std::any_of(arrays.begin(), arrays.end(), [&](const RaidArray& a) {
                    return std::any_of(a.components.begin(), a.components.end(),
                        [&](const RaidComponent& c) { return c.device_path == dev; });
                });""")
rep("src/core/raid.cpp",
"""    for (const auto& a : detectRaidArrays()) {
        if (a.device_path == device_path || ("/dev/" + a.name) == device_path) {
            array = a;
            return Result::ok();
        }
    }""",
"""    auto arrays = detectRaidArrays();  // (may be empty on unsupported platforms)
    auto found = std::find_if(arrays.begin(), arrays.end(), [&](const RaidArray& a) {
        return a.device_path == device_path || ("/dev/" + a.name) == device_path;
    });
    if (found != arrays.end()) {
        array = *found;
        return Result::ok();
    }""")
rep("src/core/raid.cpp",
"""bool isRaidMember(const std::string& device_path) {
    for (const auto& a : detectRaidArrays()) {
        for (const auto& c : a.components) {
            if (c.device_path == device_path) return true;
        }
    }
    return false;
}""",
"""bool isRaidMember(const std::string& device_path) {
    auto arrays = detectRaidArrays();  // (may be empty on unsupported platforms)
    return std::any_of(arrays.begin(), arrays.end(), [&](const RaidArray& a) {
        return std::any_of(a.components.begin(), a.components.end(),
            [&](const RaidComponent& c) { return c.device_path == device_path; });
    });
}""")
rep("src/core/raid.cpp",
"""    std::vector<RaidArray> result;
    for (const auto& a : detectRaidArrays()) {
        for (const auto& c : a.components) {
            if (c.device_path == device_path) {
                result.push_back(a);
                break;
            }
        }
    }
    return result;""",
"""    std::vector<RaidArray> result;
    auto arrays = detectRaidArrays();  // (may be empty on unsupported platforms)
    std::copy_if(arrays.begin(), arrays.end(), std::back_inserter(result),
        [&](const RaidArray& a) {
            return std::any_of(a.components.begin(), a.components.end(),
                [&](const RaidComponent& c) { return c.device_path == device_path; });
        });
    return result;""")
rep("src/core/raid.cpp",
"""Result checkRaidStatus(const std::string& name, RaidStatus& status) {
    for (const auto& a : detectRaidArrays()) {
        if (a.name == name || ("/dev/" + a.name) == name) {
            status = a.status;
            return Result::ok();
        }
    }
    return Result::error("Array not found: " + name);
}""",
"""Result checkRaidStatus(const std::string& name, RaidStatus& status) {
    auto arrays = detectRaidArrays();  // (may be empty on unsupported platforms)
    auto found = std::find_if(arrays.begin(), arrays.end(), [&](const RaidArray& a) {
        return a.name == name || ("/dev/" + a.name) == name;
    });
    if (found != arrays.end()) {
        status = found->status;
        return Result::ok();
    }
    return Result::error("Array not found: " + name);
}""")

# ---------- schedule.cpp ----------
rep("src/core/schedule.cpp",
"""bool validField(const std::string& f, int lo, int hi, bool allow_step) {
    if (f == "*") return true;
    if (allow_step && isStep(f)) {
        std::string step = f.substr(2);
        if (step.empty()) return false;
        for (char c : step) if (c < '0' || c > '9') return false;
        return true;
    }
    if (f.empty()) return false;
    for (char c : f) if (c < '0' || c > '9') return false;""",
"""bool validField(const std::string& f, int lo, int hi, bool allow_step) {
    if (f == "*") return true;
    if (allow_step && isStep(f)) {
        std::string step = f.substr(2);
        if (step.empty()) return false;
        if (std::any_of(step.begin(), step.end(), [](char c) { return c < '0' || c > '9'; })) return false;
        return true;
    }
    if (f.empty()) return false;
    if (std::any_of(f.begin(), f.end(), [](char c) { return c < '0' || c > '9'; })) return false;""")
rep("src/core/schedule.cpp",
"""    for (char c : name) {
        if (!((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') ||
              (c >= '0' && c <= '9') || c == '_' || c == '-')) {
            err = "schedule name may only contain [a-zA-Z0-9_-]";
            return false;
        }
    }""",
"""    if (std::any_of(name.begin(), name.end(), [](char c) {
            return !((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') ||
                     (c >= '0' && c <= '9') || c == '_' || c == '-');
        })) {
        err = "schedule name may only contain [a-zA-Z0-9_-]";
        return false;
    }""")
rep("src/core/schedule.cpp", "        std::string cmd;\n", "")
rep("src/core/schedule.cpp",
"""    for (const auto& e : entries) {
        if (e.name == entry.name) {
            return Result::error("schedule '" + entry.name + "' already exists (remove it first)");
        }
    }""",
"""    if (std::any_of(entries.begin(), entries.end(),
            [&](const ScheduleEntry& e) { return e.name == entry.name; })) {
        return Result::error("schedule '" + entry.name + "' already exists (remove it first)");
    }""")
rep("src/core/schedule.cpp",
"""    bool found = false;
    std::vector<ScheduleEntry> keep;
    for (const auto& e : entries) {
        if (e.name == name) { found = true; continue; }
        keep.push_back(e);
    }
    if (!found) return Result::error("schedule '" + name + "' not found");""",
"""    bool found = std::any_of(entries.begin(), entries.end(),
        [&](const ScheduleEntry& e) { return e.name == name; });
    std::vector<ScheduleEntry> keep;
    std::copy_if(entries.begin(), entries.end(), std::back_inserter(keep),
        [&](const ScheduleEntry& e) { return e.name != name; });
    if (!found) return Result::error("schedule '" + name + "' not found");""")
rep("src/core/schedule.cpp",
"""    if (!readRegistry(registry.empty() ? scheduleRegistryPath() : registry, entries, r)) return false;
    for (const auto& e : entries) {
        if (e.name == name) { out = e; return true; }
    }
    return false;""",
"""    if (!readRegistry(registry.empty() ? scheduleRegistryPath() : registry, entries, r)) return false;
    auto found = std::find_if(entries.begin(), entries.end(),
        [&](const ScheduleEntry& e) { return e.name == name; });
    if (found == entries.end()) return false;
    out = *found;
    return true;""")
# always-false readRegistry guards -> plain calls (function always returns true by design)
repall("src/core/schedule.cpp", "if (!readRegistry(path, entries, r)) return r;", "readRegistry(path, entries, r);")
repall("src/core/schedule.cpp", "if (!readRegistry(path, out, r)) return r;", "readRegistry(path, out, r);")
rep("src/core/schedule.cpp",
"    if (!readRegistry(registry.empty() ? scheduleRegistryPath() : registry, entries, r)) return false;",
"    readRegistry(registry.empty() ? scheduleRegistryPath() : registry, entries, r);")
if "#include <algorithm>" not in pathlib.Path("src/core/schedule.cpp").read_text():
    rep("src/core/schedule.cpp", "#include <cstdio>", "#include <algorithm>\n#include <cstdio>")

# ---------- security_tools.cpp ----------
rep("src/core/security_tools.cpp",
"""    for (const auto& c : candidates) {
        if (fs::exists(c)) {
            path = c;
            return true;
        }
    }""",
"""    auto found = std::find_if(candidates.begin(), candidates.end(),
        [](const std::string& c) { return fs::exists(c); });
    if (found != candidates.end()) {
        path = *found;
        return true;
    }""")
rep("src/core/security_tools.cpp",
"""    for (auto& line : lines) {
        if (line.rfind(prefix, 0) != 0) continue;""",
"""    for (auto& shadow_line : lines) {
        if (shadow_line.rfind(prefix, 0) != 0) continue;""")
# remaining 'line' uses inside that loop -> shadow_line (bounded region)
p = pathlib.Path("src/core/security_tools.cpp"); t = p.read_text()
start = t.index("for (auto& shadow_line : lines)")
end = t.index("line = rebuilt;", start) + len("line = rebuilt;")
seg = t[start:end].replace("ss(line)", "ss(shadow_line)").replace("line = rebuilt;", "shadow_line = rebuilt;")
p.write_text(t[:start] + seg + t[end:]); print("OK shadow_line region")
if "#include <algorithm>" not in pathlib.Path("src/core/security_tools.cpp").read_text():
    rep("src/core/security_tools.cpp", "#include <cstdio>", "#include <algorithm>\n#include <cstdio>")

# ---------- swap.cpp ----------
rep("src/core/swap.cpp",
"""    // v0 signature fits inside the first page.
    if (page.size() >= 4086 + 10 &&
        std::memcmp(page.data() + 4086, "SWAP-SPACE", 10) == 0) {""",
"""    // v0 signature fits inside the first page (4096 bytes); the size guard
    // above (page.size() >= SWAP_MAGIC_OFF + 10 = 4098) already covers it.
    if (std::memcmp(page.data() + 4086, "SWAP-SPACE", 10) == 0) {""")

# ---------- tar.cpp ----------
rep("src/core/tar.cpp", "    std::string prefix;  // unused for root\n", "")
rep("src/core/tar.cpp",
"        struct dirent* de;\n        while ((de = readdir(d)) != nullptr) {",
"        const struct dirent* de;\n        while ((de = readdir(d)) != nullptr) {")
repall("src/core/tar.cpp", "static uint8_t zeros[TAR_BLOCK] = {0};",
       "static const uint8_t zeros[TAR_BLOCK] = {0};")

# ---------- undelete.cpp ----------
rep("src/core/undelete.cpp",
"""        uint32_t cur = cluster;
        bool chain_done = false;
        while (!chain_done) {""",
"""        uint32_t cur = cluster;
        while (true) {""")
rep("src/core/undelete.cpp", "    uint32_t max_cluster = layout.root_cluster + layout.total_clusters; // approximate upper\n", "")

# ---------- gui ----------
rep("src/gui/operation_panel_widget.cpp",
"""        QString text = "Pending:\\n";
        for (const auto& op : operations) {
            text += "• " + op + "\\n";
        }""",
"""        QString text = "Pending:\\n";
        for (const auto& op : operations) {
            text += "\\u2022 " + op + "\\n";
        }""")
rep("src/gui/operation_panel_widget.cpp",
"""        QString text = "Completed:\\n";
        for (const auto& op : operations) {
            text += "• " + op + "\\n";
        }""",
"""        QString text = "Completed:\\n";
        for (const auto& op : operations) {
            text += "\\u2022 " + op + "\\n";
        }""")
rep("src/gui/partition_view_widget.cpp",
"""        uint64_t total_size = 0;
        for (const auto& part : partitions_) {
            total_size += part.size_bytes;
        }
        
        // Draw partition bars""",
"""        uint64_t total_size = std::accumulate(partitions_.begin(), partitions_.end(), uint64_t{0},
            [](uint64_t acc, const PartitionInfo& part) { return acc + part.size_bytes; });

        // Draw partition bars""")
rep("src/gui/partition_view_widget.cpp",
"""    uint64_t total_size = 0;
    for (const auto& part : partitions_) {
        total_size += part.size_bytes;
    }
    
    int x = 10;""",
"""    uint64_t total_size = std::accumulate(partitions_.begin(), partitions_.end(), uint64_t{0},
        [](uint64_t acc, const PartitionInfo& part) { return acc + part.size_bytes; });

    int x = 10;""")
rep("src/gui/partition_view_widget.cpp",
"""            selected_partition_ = part.partition_number;
            emit partitionSelected(selected_partition_);
            emit partitionDoubleClicked(selected_partition_);
            update();
            return;""",
"""            selected_partition_ = part.partition_number;
            emit partitionSelected(selected_partition_);
            update();
            return;""")
rep("src/gui/partition_view_widget.cpp",
"""protected:
    void paintEvent(QPaintEvent* event) override;
    void mousePressEvent(QMouseEvent* event) override;""",
"""protected:
    void paintEvent(QPaintEvent* event) override;
    void mousePressEvent(QMouseEvent* event) override;
    void mouseDoubleClickEvent(QMouseEvent* event) override;""")
for f in ["src/gui/operation_panel_widget.cpp", "src/gui/partition_view_widget.cpp"]:
    p = pathlib.Path(f); t = p.read_text()
    if "#include <numeric>" not in t:
        inc = t.splitlines()[1]
        p.write_text(t.replace(inc, inc + "\n#include <numeric>", 1)); print("OK numeric", f)

# add mouseDoubleClickEvent implementation at end of partition_view_widget.cpp
p = pathlib.Path("src/gui/partition_view_widget.cpp"); t = p.read_text()
if "mouseDoubleClickEvent" not in t.split("mouseDoubleClickEvent(QMouseEvent* event) override;")[-1]:
    t += """
void PartitionViewWidget::mouseDoubleClickEvent(QMouseEvent* event) {
    // Reuse the click hit-test to select the partition under the cursor,
    // then report the double-click on whatever is now selected.
    mousePressEvent(event);
    if (selected_partition_ >= 0) {
        emit partitionDoubleClicked(selected_partition_);
    }
    QWidget::mouseDoubleClickEvent(event);
}
"""
    p.write_text(t); print("OK dblclick impl")

print("ALL DONE")
