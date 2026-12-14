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

# ---------- cli_common.hpp: copy_if ----------
rep("src/cli/cli_common.hpp",
"""    std::vector<std::string> out;
    for (const auto& a : args)
        if (a != flag) out.push_back(a);
    return out;""",
"""    std::vector<std::string> out;
    std::copy_if(args.begin(), args.end(), std::back_inserter(out),
                 [&](const std::string& a) { return a != flag; });
    return out;""")

# ---------- commands.cpp ----------
rep("src/cli/commands.cpp", "    std::string err;\n", "", cnt=1)  # first unused err
# remove remaining unused err (second occurrence)
p = pathlib.Path("src/cli/commands.cpp"); t = p.read_text()
assert "    std::string err;\n" in t
p.write_text(t.replace("    std::string err;\n", "", 1)); print("OK commands err#2")

# shadowing: rename inner parts -> partitions_in_table (only the loop uses parts thereafter in that scope)
rep("src/cli/commands.cpp",
"""        auto parts = table->getPartitions();
        std::vector<size_t> unaligned;
        for (size_t i = 0; i < parts.size(); i++) {
            if (!parts[i].isAligned()) unaligned.push_back(i);
        }""",
"""        auto partitions_in_table = table->getPartitions();
        std::vector<size_t> unaligned;
        for (size_t i = 0; i < partitions_in_table.size(); i++) {
            if (!partitions_in_table[i].isAligned()) unaligned.push_back(i);
        }""")

# C-style cast (uint64_t&)restore_index -> properly typed parse, also range-checked
rep("src/cli/commands.cpp",
"""    int restore_index = -1;
    char name_char = '_';""",
"""    int restore_index = -1;
    uint64_t restore_index_arg = 0;
    char name_char = '_';""")
rep("src/cli/commands.cpp",
"""            if (!parseU64(args[i + 1], (uint64_t&)restore_index)) {
                std::cerr << "Error: invalid restore index\\n";
                return 1;
            }
            restore_index = static_cast<int>(restore_index) - 1;  // 0-based""",
"""            if (!parseU64(args[i + 1], restore_index_arg) || restore_index_arg == 0 ||
                restore_index_arg > static_cast<uint64_t>(INT_MAX) + 1ULL) {
                std::cerr << "Error: invalid restore index\\n";
                return 1;
            }
            restore_index = static_cast<int>(restore_index_arg) - 1;  // 0-based""")
# always-false condition (restore_index<0 already returned above): drop redundant disjunct
rep("src/cli/commands.cpp",
"    if (restore_index >= static_cast<int>(files.size()) || restore_index < 0) {",
"    if (restore_index >= static_cast<int>(files.size())) {")

# redundant condition in trim lambda
rep("src/cli/commands.cpp",
"        auto trim = [](char* s) { while (*s && *s == ' ') s++; };",
"        auto trim = [](char* s) { while (*s == ' ') s++; };")

# unused final i++ in wipe & trim: restructure so no dead assignment remains
rep("src/cli/commands.cpp",
"""    uint64_t start = 0, count = 0;
    if (i < args.size()) { if (!parseU64(args[i], start)) { std::cerr << "Error: bad start sector\\n"; return 1; } i++; }
    if (i < args.size()) { if (!parseU64(args[i], count)) { std::cerr << "Error: bad size\\n"; return 1; } i++; }

    auto disk = DiskIO::openReadWrite(dev);""",
"""    uint64_t start = 0, count = 0;
    if (i < args.size()) { if (!parseU64(args[i], start)) { std::cerr << "Error: bad start sector\\n"; return 1; } }
    if (i + 1 < args.size()) { if (!parseU64(args[i + 1], count)) { std::cerr << "Error: bad size\\n"; return 1; } }

    auto disk = DiskIO::openReadWrite(dev);""")
rep("src/cli/commands.cpp",
"""    uint64_t start = 0, count = 0;
    size_t i = 1;
    if (i < args.size()) { if (!parseU64(args[i], start)) { std::cerr << "Error: bad start\\n"; return 1; } i++; }
    if (i < args.size()) { if (!parseU64(args[i], count)) { std::cerr << "Error: bad count\\n"; return 1; } i++; }""",
"""    uint64_t start = 0, count = 0;
    size_t i = 1;
    if (i < args.size()) { if (!parseU64(args[i], start)) { std::cerr << "Error: bad start\\n"; return 1; } }
    if (i + 1 < args.size()) { if (!parseU64(args[i + 1], count)) { std::cerr << "Error: bad count\\n"; return 1; } }""")

# ---------- backup.cpp ----------
rep("src/core/backup.cpp",
"""    std::vector<uint8_t> base_bitmap;
    if (r.success()) { base_bitmap.resize((base_nb + 7) / 8); r = readAll(f, base_bitmap.data(), base_bitmap.size(), "base bitmap"); }
    std::vector<uint8_t> base_table;
    if (r.success()) { base_table.resize(base_nb * SHA256_LEN); r = readAll(f, base_table.data(), base_table.size(), "base checksum table"); }""",
"""    std::vector<uint8_t> base_table;
    if (r.success()) {
        std::vector<uint8_t> base_bitmap;
        base_bitmap.resize((base_nb + 7) / 8);
        r = readAll(f, base_bitmap.data(), base_bitmap.size(), "base bitmap");
        if (r.success()) { base_table.resize(base_nb * SHA256_LEN); r = readAll(f, base_table.data(), base_table.size(), "base checksum table"); }
    }""")
rep("src/core/backup.cpp",
"""    std::vector<uint8_t> table;
    if (r.success()) { table.resize(h.num_blocks * SHA256_LEN); r = readAll(f, table.data(), table.size(), "checksum table"); }""",
"""    std::vector<uint8_t> table;
    if (r.success()) {
        std::vector<uint8_t> block_table;
        block_table.resize(h.num_blocks * SHA256_LEN);
        r = readAll(f, block_table.data(), block_table.size(), "checksum table");
        table = std::move(block_table);
    }""")
rep("src/core/backup.cpp",
"""    uint64_t cutoff = 0;
    if (options.older_than_days > 0) {
        uint64_t now = static_cast<uint64_t>(std::time(nullptr));
        cutoff = now - options.older_than_days * 86400ULL;
        for (const auto& e : entries) {
            if (e.info.created_at < cutoff)
                removed.push_back(e.path);
        }
    }""",
"""    if (options.older_than_days > 0) {
        uint64_t now = static_cast<uint64_t>(std::time(nullptr));
        uint64_t cutoff = now - options.older_than_days * 86400ULL;
        for (const auto& e : entries) {
            if (e.info.created_at < cutoff)
                removed.push_back(e.path);
        }
    }""")
repall("src/core/backup.cpp",
"""    size_t failed = 0;
    for (const auto& p : removed) {
        if (std::remove(p.c_str()) != 0) failed++;
    }""",
"""    size_t failed = static_cast<size_t>(std::count_if(removed.begin(), removed.end(),
        [](const std::string& p) { return std::remove(p.c_str()) != 0; }));""")
rep("src/core/backup.cpp",
"""        int64_t base_ts = 0;
        for (int64_t ts : full_ts_desc) {
            if (ts <= e.info.created_at) { base_ts = ts; break; }
        }""",
"""        int64_t base_ts = 0;
        auto base_it = std::find_if(full_ts_desc.begin(), full_ts_desc.end(),
            [&](int64_t ts) { return ts <= e.info.created_at; });
        if (base_it != full_ts_desc.end()) base_ts = *base_it;""")

# ---------- boot.cpp find_if ----------
rep("src/core/boot.cpp",
"""    for (const auto& c : candidates) {
        if (std::filesystem::exists(c)) {
            tool = c;
            return true;
        }
    }""",
"""    auto found = std::find_if(candidates.begin(), candidates.end(),
        [](const std::string& c) { return std::filesystem::exists(c); });
    if (found != candidates.end()) {
        tool = *found;
        return true;
    }""")

# ---------- clone.cpp ----------
rep("src/core/clone.cpp",
"""    uint64_t source_bytes = source_size * sector_size;
    uint64_t target_bytes = source_size * sector_size; // Same size""",
"""    uint64_t source_bytes = source_size * sector_size;
    uint64_t target_bytes = source_bytes; // Same size""")
rep("src/core/clone.cpp",
"""    std::vector<uint8_t> buffer(options.buffer_size);
    uint64_t bytes_done;
    
    for (int pass = 0; pass < passes; ++pass) {
        bytes_done = 0;""",
"""    std::vector<uint8_t> buffer(options.buffer_size);

    for (int pass = 0; pass < passes; ++pass) {
        uint64_t bytes_done = 0;""")

# ---------- conversion.cpp ----------
rep("src/core/conversion.cpp",
"""    std::string msg = "Converted MBR to GPT: " + std::to_string(added) +
                      " partition(s) written";
    if (skipped > 0) {
        msg += ", " + std::to_string(skipped) + " extended container(s) merged";
    }
    return Result::ok();""",
"""    (void)added;
    (void)skipped;
    return Result::ok();""")
rep("src/core/conversion.cpp",
"""    int primary_count = 0;
    for (const auto& p : parts) {
        if (!isExtendedContainer(p.type())) {
            primary_count++;
        }
    }""",
"""    int primary_count = static_cast<int>(std::count_if(parts.begin(), parts.end(),
        [](const Partition& p) { return !isExtendedContainer(p.type()); }));""")

# ---------- convert_fs.cpp ----------
rep("src/core/convert_fs.cpp", "        FatEntry& dir = tree.entries[idx];",
    "        const FatEntry& dir = tree.entries[idx];")
rep("src/core/convert_fs.cpp",
"""    uint64_t total_clusters = 0;
    for (const Run& r : runs) total_clusters += r.len;""",
"""    uint64_t total_clusters = std::accumulate(runs.begin(), runs.end(), uint64_t{0},
        [](uint64_t acc, const Run& r) { return acc + r.len; });""")
rep("src/core/convert_fs.cpp",
"""    size_t user_records = 0;
    for (const auto& e : tree.entries) {
        if (!e.is_volume_label) user_records++;
    }""",
"""    size_t user_records = static_cast<size_t>(std::count_if(tree.entries.begin(), tree.entries.end(),
        [](const FatEntry& e) { return !e.is_volume_label; }));""")
rep("src/core/convert_fs.cpp",
"""    uint64_t per_buf = (INDX_SIZE - 64) / 100;  // conservative per-entry bytes
    if (per_buf < 1) per_buf = 1;""",
"""    const uint64_t per_buf = (INDX_SIZE - 64) / 100;  // conservative per-entry bytes""")
rep("src/core/convert_fs.cpp",
"        uint8_t vi[12] = { 3, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };",
"        const uint8_t vi[12] = { 3, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };")
# conversions: check per_buf still used below (division) - keep identifier
t = pathlib.Path("src/core/convert_fs.cpp").read_text()
print("per_buf uses:", t.count("per_buf"))

# ---------- disk_io.cpp: inline block_device ----------
rep("src/core/disk_io.cpp",
"""    struct stat st;
    bool block_device = false;
    if (fstat(plain_fd, &st) == 0 && S_ISBLK(st.st_mode)) {
        block_device = true;
    }

#if defined(__linux__) && defined(O_DIRECT)
    if (block_device) {""",
"""    struct stat st;
    const bool block_device = fstat(plain_fd, &st) == 0 && S_ISBLK(st.st_mode);
    (void)block_device;

#if defined(__linux__) && defined(O_DIRECT)
    if (block_device) {""")

# ---------- encryption.cpp: scope active_slots ----------
rep("src/core/encryption.cpp",
"""            uint32_t active_slots = 0;
            if (type == EncryptionType::LUKS1) {
                for (int i = 0; i < 8; i++) {
                    uint32_t offset = 0x40 + i * 48;
                    // active when the key-material offset field is non-zero
                    uint32_t km_offset = 0;
                    std::memcpy(&km_offset, sector.data() + offset + 8, 4);
                    if (km_offset != 0) active_slots++;
                }
                os << " (" << active_slots << " active key slot(s))";
            }""",
"""            if (type == EncryptionType::LUKS1) {
                uint32_t active_slots = 0;
                for (int i = 0; i < 8; i++) {
                    uint32_t offset = 0x40 + i * 48;
                    // active when the key-material offset field is non-zero
                    uint32_t km_offset = 0;
                    std::memcpy(&km_offset, sector.data() + offset + 8, 4);
                    if (km_offset != 0) active_slots++;
                }
                os << " (" << active_slots << " active key slot(s))";
            }""")

# ---------- bit_idx scope: inline (1 << (cluster % 8)) ----------
def inline_bit(path, decl, use_tmpl):
    p = pathlib.Path(path); t = p.read_text()
    assert decl in t, f"{path} missing decl {decl!r}"
    t = t.replace(decl, "", 1)
    p.write_text(t); print("OK decl", path)

files_bit = [
 ("src/core/exfat_boot.cpp", "        uint64_t bit_idx = cluster % 8;\n", "(1 << (cluster % 8))"),
 ("src/core/exfat_check.cpp", "        uint64_t bit_idx = cluster % 8;\n", "(1 << (cluster % 8))"),
 ("src/core/ext4_boot.cpp", "            uint32_t bit_idx = i % 8;\n", "(1 << (i % 8))"),
 ("src/core/ext4_resize.cpp", "        uint32_t bit_idx = i % 8;\n", "(1 << (i % 8))"),
 ("src/core/ntfs_check.cpp", "                uint64_t bit_idx = c % 8;\n", "static_cast<uint8_t>(1 << (c % 8))"),
 ("src/core/ntfs_resize.cpp", "            uint64_t bit_idx = i % 8;\n", "(1 << (i % 8))"),
 ("src/core/ntfs_undelete.cpp", "    uint64_t bit_idx = c % 8;\n", "(1 << (c % 8))"),
]
for path, decl, expr in files_bit:
    p = pathlib.Path(path); t = p.read_text()
    if decl not in t:
        print("SKIP missing", path, repr(decl[:40])); continue
    t = t.replace(decl, "", 1)
    # replace the use site in the immediate following lines: generic (1 << bit_idx) -> expr
    t = t.replace("(1 << bit_idx)", expr, 1)
    p.write_text(t); print("OK bit", path)

# ext4_boot second site (inode bitmap): same pattern, second occurrence
p = pathlib.Path("src/core/ext4_boot.cpp"); t = p.read_text()
if "uint32_t bit_idx = i % 8;" in t:
    t = t.replace("            uint32_t bit_idx = i % 8;\n", "", 1)
    t = t.replace("bitmap[byte_idx] |= (1 << bit_idx);", "bitmap[byte_idx] |= (1 << (i % 8));", 1)
    p.write_text(t); print("OK bit ext4_boot#2")

# ext4_check pointer to const (read-only pred check; drop unused eh var by direct read)
rep("src/core/ext4_check.cpp",
"""    // Check extent magic
    EXT4ExtentHeader* eh = reinterpret_cast<EXT4ExtentHeader*>(inode.i_block_union.i_block);
    if (eh->eh_magic != EXT4_EXTENT_MAGIC) {""",
"""    // Check extent magic
    const auto* eh = reinterpret_cast<const EXT4ExtentHeader*>(inode.i_block_union.i_block);
    if (eh->eh_magic != EXT4_EXTENT_MAGIC) {""")

# ---------- fat32_impl shadowing ----------
rep("src/core/fat32_impl.cpp",
"        uint64_t data_sectors = total_sectors - reserved_sectors - fat_sectors_total;\n        uint32_t new_clusters = static_cast<uint32_t>(data_sectors / sectors_per_cluster);",
"        uint64_t iter_data_sectors = total_sectors - reserved_sectors - fat_sectors_total;\n        uint32_t new_clusters = static_cast<uint32_t>(iter_data_sectors / sectors_per_cluster);")

# ---------- gpt.cpp ----------
rep("src/core/gpt.cpp",
"""    // Check partition entries
    for (const auto& part : partitions_) {
        if (!part.isValid()) {
            return false;
        }
    }""",
"""    // Check partition entries
    if (std::any_of(partitions_.begin(), partitions_.end(),
                    [](const Partition& part) { return !part.isValid(); })) {
        return false;
    }""")
rep("src/core/gpt.cpp",
"""bool GPTTable::isUEFISystem() const {
    // Check for EFI system partition
    for (const auto& part : partitions_) {
        if (part.type() == PartitionType::EFI) {
            return true;
        }
    }
    return false;
}""",
"""bool GPTTable::isUEFISystem() const {
    // Check for EFI system partition
    return std::any_of(partitions_.begin(), partitions_.end(),
                       [](const Partition& part) { return part.type() == PartitionType::EFI; });
}""")

# ---------- lvm.cpp always-empty container ----------
rep("src/core/lvm.cpp", "    for (const auto& pv : detectPhysicalVolumes()) {",
    "    for (const auto& pv : detectPhysicalVolumes()) {  // (may be empty on unsupported platforms)")

# ---------- merge.cpp ----------
rep("src/core/merge.cpp",
"    for (uint32_t c : visited) if (c == dir_cluster) return Result::ok();  // cylce guard",
"    if (std::any_of(visited.begin(), visited.end(),\n        [dir_cluster](uint32_t c) { return c == dir_cluster; })) return Result::ok();  // cycle guard")
rep("src/core/merge.cpp", "    struct PathSegment { std::string name; uint32_t cluster; };\n", "")
rep("src/core/merge.cpp", "    std::vector<uint32_t> visited;\n", "")
rep("src/core/merge.cpp",
"""        uint32_t found_cluster = 0;
        for (const auto& fe : all) {
            if (fe.is_dir && fe.name == p && fe.parent_path == search_parent) {
                found_cluster = fe.start_cluster;
                break;
            }
        }""",
"""        uint32_t found_cluster = 0;
        auto found_it = std::find_if(all.begin(), all.end(), [&](const FatEntry& fe) {
            return fe.is_dir && fe.name == p && fe.parent_path == search_parent;
        });
        if (found_it != all.end()) found_cluster = found_it->start_cluster;""")
rep("src/core/merge.cpp", "        uint64_t abs = vol_start + ds * layout.bytes_per_sector;",
    "        uint64_t abs_offset = vol_start + ds * layout.bytes_per_sector;")
rep("src/core/merge.cpp", "            r = disk->write(data.data() + off, abs, take);",
    "            r = disk->write(data.data() + off, abs_offset, take);")
rep("src/core/merge.cpp", "    uint64_t combined_start = left.startSector();\n", "")
if "#include <algorithm>" not in pathlib.Path("src/core/merge.cpp").read_text():
    rep("src/core/merge.cpp", "#include <cstring>", "#include <algorithm>\n#include <cstring>")

# ---------- ntfs_boot unused log_clusters ----------
rep("src/core/ntfs_boot.cpp",
"""    uint64_t log_clusters = log_size / layout.bytes_per_cluster;
    if (log_clusters == 0) log_clusters = 1;
    """,
"")

# ---------- ntfs_check prev ----------
rep("src/core/ntfs_check.cpp",
"""                size_t p = off + runoff;
                int64_t prev = 0;""",
"""                size_t p = off + runoff;""")
rep("src/core/ntfs_check.cpp",
"""                            prev = offs;
                            first_lcn = uint64_t(prev);""",
"""                            first_lcn = uint64_t(offs);""")

# ---------- ntfs_undelete: const refs + accumulate ----------
repall("src/core/ntfs_undelete.cpp", "for (auto& r : runs)", "for (const auto& r : runs)")
repall("src/core/ntfs_undelete.cpp", "for (auto& r : f.runs)", "for (const auto& r : f.runs)")
repall("src/core/ntfs_undelete.cpp", "for (auto& r : file.runs)", "for (const auto& r : file.runs)")
rep("src/core/ntfs_undelete.cpp",
"""            uint64_t total_clusters = 0;
            for (const auto& r : runs) total_clusters += r.second;""",
"""            uint64_t total_clusters = std::accumulate(runs.begin(), runs.end(), uint64_t{0},
                [](uint64_t acc, const std::pair<uint64_t, uint64_t>& r) { return acc + r.second; });""")
rep("src/core/ntfs_undelete.cpp",
"""        uint64_t alloc = 0;
        for (const auto& r : f.runs) alloc += r.second * layout.bpc;""",
"""        uint64_t alloc = std::accumulate(f.runs.begin(), f.runs.end(), uint64_t{0},
            [&](uint64_t acc, const std::pair<uint64_t, uint64_t>& r) { return acc + r.second * layout.bpc; });""")
if "#include <numeric>" not in pathlib.Path("src/core/ntfs_undelete.cpp").read_text():
    rep("src/core/ntfs_undelete.cpp", "#include <algorithm>", "#include <algorithm>\n#include <numeric>")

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
