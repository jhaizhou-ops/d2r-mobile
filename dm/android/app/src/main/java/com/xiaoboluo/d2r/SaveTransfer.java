package com.xiaoboluo.d2r;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;
import java.util.UUID;

// 存档导出 / 导入（#140、#174、#193）：存档在 App 的内部目录 files/save，没 root 拿不出来，卸载就没了。不加菜单，按 #140 的提法用游戏文件夹
// Download/S2X/D2R Mobile/ 里的记号：
// · 放一个名为 export 的文件（或文件夹）再打开 App：files/save 整个拷到 save-export/<日期-时间>/，然后删掉记号；
// · 放一个 save-import 文件夹再打开 App：里面的存档（一个角色一个文件夹，<名字>/<名字>.d2s，与导出的一样；也认导出那一层 <日期-时间>/）**加进**
//   files/save，手机上已有的一样不动：同名角色不导（报给玩家），设置（Settings）只在手机上还没有时才导。共享仓库（ModernSharedStash…）手机上没有就整个拷进来；
//   已经有了就并：备份那份打成包放进局内并回的收件箱 files/save/_cloudinbox/<毫秒>-import/mine.pack（格式同 dm_cloudsync.c pack_write，不带基准 base.pack），
//   进局打开储藏箱时由 dm_cloudmerge.c 把「现在仓库里没有的」物品逐件放进背包（同一件不重复给）、金币加进共享仓库——和 iOS 上 iCloud 两份仓库分叉的并回同一条路。
//   同一份共享仓库（内容摘要相同，记在条目里的 import.sha256）只并一次，免得重复导入把金币加两遍。
//   编年史仓库存的物品在存档根的侧文件 <共享仓库名>.swvault 里（不在仓库文件夹里，dm_vault.c）：手机上没有就拷进来（进局读入时已在存档里的件会被去掉，
//   不会多出一份）；已有且内容不同就随共享仓库一起进并回收件箱（包里路径 <共享仓库名>.swvault，dm_cloudmerge.c 照读），缺的件进局还到背包。
//   极乐世界角色的名单在存档根的 sw_elysium.txt（一行一个角色名，dm_elysium.c）：只对这一次导进来的角色照备份设——备份名单里有就加进手机名单，
//   没有就从手机名单去掉（手机上删掉的同名旧角色可能还留在名单里）；手机上别的名字不动。不然导进来的极乐世界角色会变成普通角色。
//   这台手机自己导出的备份（导出时写进 export-source.txt 的安装标识与本机 files/save-transfer-id 相同）导回来时共享仓库不并：
//   金币会再加一遍，备份之后拿出仓库的物品也会再给一份；别的手机的备份照常并。卸载重装后标识是新的（那时手机上也没有共享仓库了）。
//   导完把 save-import 改名为 save-import.done-<日期-时间>，下次不会再导；里面认不出存档就一个字节不动、改名为 save-import.rejected-<日期-时间>。
// 只在原生库加载之前做（DmActivity.startHost）：游戏还没挂载存档，files/save 是上次提交的版本；残留的 save.work 下次挂载时丢弃（hle_fs.c）。
// 纯 Java，不碰 Android 的类，可在主机上测（dm/android/tests/SaveTransferTest.java）
// Save export / import (#140, #174, #193): saves live in the App's internal files/save, which cannot be reached without root and goes away on uninstall.
// No menu is added; as #140 proposes, markers in the game folder Download/S2X/D2R Mobile/ drive it:
// - put a file (or folder) named export there and open the App: files/save is copied to save-export/<date-time>/, then the marker is deleted;
// - put a save-import folder there and open the App: the saves in it (one folder per character, <name>/<name>.d2s, the same as an export; the
//   <date-time>/ level of an export is accepted too) are **added** to files/save, and nothing already on the phone is touched: a character whose
//   name is taken is not imported (and is reported to the player), and the settings (Settings) are only imported while the phone has none. A shared
//   stash (ModernSharedStash...) the phone lacks is copied in whole; one it already has is merged: the backup's copy is packed into the in-game
//   merge inbox files/save/_cloudinbox/<millis>-import/mine.pack (the format of dm_cloudsync.c pack_write, without a base.pack), and when the
//   stash is opened in game dm_cloudmerge.c puts the items the current stash does not have into the inventory one by one (the same item is not
//   given twice) and adds the gold to the shared stash -- the same path as merging a forked iCloud stash on iOS. The same shared stash (same
//   content digest, kept in the entry as import.sha256) is merged only once, so importing it again does not add its gold twice. The items stored in
//   the Chronicle stash live in a side file at the saves root, <shared stash name>.swvault (not in the stash folder, dm_vault.c): one the phone lacks
//   is copied in (on load the game drops any of its items already in a save, so nothing is doubled); one the phone already has with different
//   contents goes into the merge inbox with the shared stash (path <shared stash name>.swvault in the pack, which dm_cloudmerge.c reads), and the
//   missing items come back to the inventory in game. The list of Elysium characters is sw_elysium.txt at the saves root (one character name
//   per line, dm_elysium.c): it is set from the backup for the characters this import adds, and only for them -- a name in the backup's list is
//   added to the phone's list, a name that is not there is removed from it (the phone's list may still hold an earlier character of the same name
//   that was deleted); the phone's other names stay. Otherwise an imported Elysium character would turn into a normal one. A backup this
//   phone exported itself (the install id written to export-source.txt on export equals this phone's files/save-transfer-id) is not merged into
//   the shared stash when imported back: its gold would be added again, and items taken out of the stash since the backup would be given a second
//   time; backups from other phones are merged as usual. After an uninstall and reinstall the id is new (and the phone has no shared stash then). Afterwards save-import is renamed to save-import.done-<date-time>, so it is not imported again; when no
//   saves are recognised in it, nothing is touched and it is renamed to save-import.rejected-<date-time>.
// Only done before the native library loads (DmActivity.startHost): the game has not mounted the saves yet, so files/save is the last committed
// version; a leftover save.work is discarded at the next mount (hle_fs.c). Plain Java without Android classes, testable on the host
// (dm/android/tests/SaveTransferTest.java)
final class SaveTransfer {
    private SaveTransfer() {}

    static final int EXPORTED = 1, EXPORT_EMPTY = 2, IMPORTED = 3, IMPORT_REJECTED = 4, FAILED = 5, IMPORT_PARTIAL = 6;
    static final String EXPORT_MARKER = "export", EXPORT_DIR = "save-export", IMPORT_DIR = "save-import", INBOX = "_cloudinbox";
    static final String SOURCE_FILE = "export-source.txt", ID_FILE = "save-transfer-id", ELYSIUM = "sw_elysium.txt";
    static final int MERGE_NONE = 0, MERGE_QUEUED = 1, MERGE_ALREADY = 2, MERGE_SAME_PHONE = 3;

    // kind = 上面的结果之一；path = 相对游戏文件夹的路径（导出到哪 / 认不出时改成的名字）或导进来的名字（逗号隔开），失败时是原因；
    // skipped = 导入时手机上已有、没导的名字（逗号隔开，没有为 null）
    // kind = one of the results above; path = a path relative to the game folder (where the export went / what an unrecognised folder was renamed
    // to), or the names imported (comma separated), or the reason on failure; skipped = the names already on the phone and not imported (comma
    // separated, null when none)
    // merge = 共享仓库：MERGE_NONE 没并 / MERGE_QUEUED 放进了收件箱、进局开箱时并 / MERGE_ALREADY 这一份以前并过 / MERGE_SAME_PHONE 这台手机自己的备份，不并
    // merge = shared stash: MERGE_NONE not merged / MERGE_QUEUED put in the inbox, merged on stash open in game / MERGE_ALREADY this copy was merged before /
    // MERGE_SAME_PHONE a backup of this same phone, not merged
    static final class Result {
        final int kind, merge; final String path, skipped;
        Result(int kind, String path) { this(kind, path, null, MERGE_NONE); }
        Result(int kind, String path, String skipped, int merge) { this.kind = kind; this.path = path; this.skipped = skipped; this.merge = merge; }
    }

    // game = Download/S2X/D2R Mobile/，save = files/save，stamp = 日期-时间（如 20261101-153000）；没有记号时返回空表
    // game = Download/S2X/D2R Mobile/, save = files/save, stamp = date-time (e.g. 20261101-153000); returns an empty list without markers
    static List<Result> run(File game, File save, String stamp) {
        List<Result> out = new ArrayList<>();
        File marker = new File(game, EXPORT_MARKER);
        if (marker.exists()) {
            try {
                if (!hasFiles(save)) out.add(new Result(EXPORT_EMPTY, null));
                else out.add(new Result(EXPORTED, exportTo(game, save, stamp)));
                deleteTree(marker);
            } catch (IOException e) { out.add(new Result(FAILED, reason(e))); }
        }
        File in = new File(game, IMPORT_DIR);
        if (in.isDirectory()) {
            try {
                arrangePcLayout(in);
                File root = savesRoot(in);
                if (root == null) {
                    File rejected = unused(new File(game, IMPORT_DIR + ".rejected-" + stamp));
                    moveDir(in, rejected);
                    out.add(new Result(IMPORT_REJECTED, rejected.getName()));
                } else out.add(importFrom(game, root, in, save, stamp));
            } catch (IOException e) { out.add(new Result(FAILED, reason(e))); }
        }
        return out;
    }

    private static String exportTo(File game, File save, String stamp) throws IOException {
        File target = unused(new File(new File(game, EXPORT_DIR), stamp));
        copyComplete(save, target, installId(save));
        return EXPORT_DIR + "/" + target.getName();
    }

    // 逐项加：角色文件夹、共享仓库文件夹、Settings、编年史仓库侧文件；手机上已有同名的跳过（已有的共享仓库、内容不同的编年史仓库侧文件改走并回收件箱）。每项先拷进 files/save.import.part/<名字>（存档目录旁边，不在里面），拷完再改名到位，
    // 中途失败不留半个角色；别的文件（说明、系统生成的小文件）不导。按名字顺序导。
    // 中途失败时，这一次已经加进来的几项再删掉，存档回到导入之前（提示里「原存档没动」才是真的），save-import 不改名、下次打开再导；
    // 删不掉（极少见）就报 IMPORT_PARTIAL，提示里列出已经加进来的名字
    // Add item by item: character folders, shared stash folders, Settings, the Chronicle stash side file; anything whose name the phone already has is
    // skipped (a shared stash the phone already has, and a Chronicle stash side file with different contents, go to the merge inbox instead). Each item is copied into files/save.import.part/<name> first (next to the save directory, not
    // inside it) and renamed into place once complete, so a failure halfway leaves no half character; other files (notes, small files the system makes)
    // are not imported. Items are imported in name order. When it fails halfway, the items this run already added are deleted again, so the saves are as
    // before the import (and the message's "your saves are unchanged" is true); save-import is not renamed and is imported again at the next start. If
    // they cannot be deleted (rare), the result is IMPORT_PARTIAL and the message lists the names already added
    private static Result importFrom(File game, File root, File in, File save, String stamp) throws IOException {
        File[] list = root.listFiles();
        if (list == null) throw new IOException("list " + root.getName());
        Arrays.sort(list, (a, b) -> a.getName().compareTo(b.getName()));
        if (!save.isDirectory() && !save.mkdirs()) throw new IOException("mkdir " + save.getName());
        File part = new File(save.getAbsoluteFile().getParentFile(), save.getName() + ".import.part");
        deleteTree(part);
        StringBuilder added = new StringBuilder(), skipped = new StringBuilder();
        List<File> stashes = new ArrayList<>(), vaults = new ArrayList<>(), placed = new ArrayList<>();
        List<String> characters = new ArrayList<>();
        ListBefore elysium = null;
        byte[] buffer = new byte[1 << 16];
        int merge;
        try {
            try {
                for (File c : list) {
                    // 编年史仓库侧文件（存档根的单个文件，#241：原先只导文件夹，它被漏掉，存进编年史的物品全没了）
                    // The Chronicle stash side file (a single file at the saves root, #241: only folders used to be imported, so it was left behind and every item stored in the Chronicle was lost)
                    if (isVault(c)) {
                        File dst = new File(save, c.getName());
                        if (dst.exists()) { if (!sameBytes(c, dst)) vaults.add(c); continue; }
                        if (!part.isDirectory() && !part.mkdirs()) throw new IOException("mkdir " + part.getName());
                        File tmp = new File(part, c.getName());
                        copyTree(c, tmp, buffer);
                        if (!tmp.renameTo(dst)) throw new IOException("rename " + c.getName());
                        placed.add(dst); append(added, c.getName());
                        continue;
                    }
                    if (!c.isDirectory() || !(isCharacter(c) || isStash(c) || c.getName().equals("Settings"))) continue;
                    // 角色文件夹按里面那份 .d2s 的名字（大小写照它）放进来。#281：玩家把 Zanna 的文件放在 zanna/ 下，Download 不分大小写，
                    // 所以认得出来；拷进区分大小写的 files/save 后文件夹与文件名对不上，游戏读不进她。名字只差大小写的文件一并改成同一个写法。
                    // A character folder is placed under the name of its .d2s file, with that file's capitalisation. #281: the player put Zanna's
                    // files in zanna/; Download ignores case, so it was recognised, but in the case-sensitive files/save the folder and the file
                    // names no longer matched and the game could not load her. Files whose names differ from it only in case are renamed to match.
                    boolean character = isCharacter(c);
                    String name = character ? characterName(c) : c.getName();
                    File dst = new File(save, name);
                    if (dst.exists() && isStash(c)) { stashes.add(c); continue; }
                    if (dst.exists()) { append(skipped, name); continue; }
                    File tmp = new File(part, name);
                    copyTree(c, tmp, buffer);
                    if (character) matchCase(tmp, name);
                    if (!tmp.renameTo(dst)) throw new IOException("rename " + name);
                    placed.add(dst); append(added, name);
                    if (character) characters.add(name);
                }
            } finally { deleteTree(part); }
            elysium = elysium(root, save, characters);
            merge = stashes.isEmpty() && vaults.isEmpty() ? MERGE_NONE : fromThisPhone(root, save) ? MERGE_SAME_PHONE : queueMerge(save, stashes, vaults);
        } catch (IOException e) {
            // 撤回这一次已经加进来的（都是手机上原来没有的，删掉就回到导入之前）
            // Take back what this run already added (none of it was on the phone before, so deleting it restores the state before the import)
            StringBuilder kept = new StringBuilder();
            for (File p : placed) { try { deleteTree(p); } catch (IOException ignored) { } if (p.exists()) append(kept, p.getName()); }
            if (elysium != null) { try { elysium.restore(); } catch (IOException x) { append(kept, ELYSIUM); } }
            if (kept.length() == 0) throw e;
            return new Result(IMPORT_PARTIAL, reason(e), kept.toString(), MERGE_NONE);
        }
        // 加完：save-import 改不了名也不算失败（下次打开再导一遍，已有的都会跳过）
        // Done adding: failing to rename save-import is not a failure (the next start imports again, and everything already there is skipped)
        File done = unused(new File(game, IMPORT_DIR + ".done-" + stamp));
        try { moveDir(in, done); } catch (IOException ignored) { }
        return new Result(IMPORTED, added.length() == 0 ? null : added.toString(), skipped.length() == 0 ? null : skipped.toString(), merge);
    }

    // 备份那份共享仓库进并回收件箱：files/save/_cloudinbox/<毫秒>-import/{mine.pack, import.sha256}，先写在 .part 里、齐了再改名（收件箱里只会看到整个条目）。
    // 包：magic "SWPK1\n\0\0" | 时刻 u64 | 标志 u32（0）| 文件数 u32 | 每个文件：路径长 u16、路径（相对存档目录）、修改时间 u64（毫秒）、长度 u32、内容，小端（dm_cloudsync.c）。
    // 收件箱里已有摘要相同的条目就不再放
    // The backup's shared stash goes into the merge inbox: files/save/_cloudinbox/<millis>-import/{mine.pack, import.sha256}, written in .part first and
    // renamed once complete (the inbox only ever sees whole entries). Pack: magic "SWPK1\n\0\0" | timestamp u64 | flags u32 (0) | file count u32 | per file:
    // path length u16, path (relative to the save directory), modification time u64 (ms), length u32, contents, little endian (dm_cloudsync.c). Not
    // added again when the inbox already has an entry with the same digest
    private static int queueMerge(File save, List<File> stashes, List<File> vaults) throws IOException {
        List<File> files = new ArrayList<>(); List<String> rels = new ArrayList<>();
        for (File d : stashes) collect(d, d.getName(), files, rels);
        for (File v : vaults) { files.add(v); rels.add(v.getName()); }
        if (files.size() > 64) throw new IOException("stash files " + files.size());
        Integer[] order = new Integer[files.size()];
        for (int i = 0; i < order.length; i++) order[i] = i;
        Arrays.sort(order, (a, b) -> rels.get(a).compareTo(rels.get(b)));
        byte[][] data = new byte[order.length][];
        MessageDigest md;
        try { md = MessageDigest.getInstance("SHA-256"); } catch (NoSuchAlgorithmException e) { throw new IOException("sha256"); }
        for (int k = 0; k < order.length; k++) {
            int i = order[k]; data[k] = Files.readAllBytes(files.get(i).toPath());
            md.update(rels.get(i).getBytes(StandardCharsets.UTF_8)); md.update((byte) 0); md.update(data[k]); md.update((byte) 0);
        }
        String digest = hex(md.digest());
        File inbox = new File(save, INBOX);
        File[] entries = inbox.listFiles();
        if (entries != null) for (File e : entries) {
            File h = new File(e, "import.sha256");
            if (h.isFile() && digest.equals(new String(Files.readAllBytes(h.toPath()), StandardCharsets.US_ASCII).trim())) return MERGE_ALREADY;
        }
        long now = System.currentTimeMillis();
        File entry = unused(new File(inbox, now + "-import"));
        File part = new File(entry.getPath() + ".part");
        deleteTree(part);
        if (!part.mkdirs()) throw new IOException("mkdir " + part.getName());
        try (OutputStream out = new FileOutputStream(new File(part, "mine.pack"))) {
            ByteArrayOutputStream b = new ByteArrayOutputStream();
            b.write(new byte[] { 'S', 'W', 'P', 'K', '1', '\n', 0, 0 }); le(b, now, 8); le(b, 0, 4); le(b, order.length, 4);
            for (int k = 0; k < order.length; k++) {
                int i = order[k]; byte[] p = rels.get(i).getBytes(StandardCharsets.UTF_8);
                if (p.length >= 256) throw new IOException("path " + rels.get(i));
                le(b, p.length, 2); b.write(p); le(b, files.get(i).lastModified(), 8); le(b, data[k].length, 4); b.write(data[k]);
            }
            b.writeTo(out);
        }
        Files.write(new File(part, "import.sha256").toPath(), (digest + "\n").getBytes(StandardCharsets.US_ASCII));
        if (!part.renameTo(entry)) { deleteTree(part); throw new IOException("rename " + entry.getName()); }
        return MERGE_QUEUED;
    }

    // 极乐世界名单：对这一次导进来的角色（characters）照备份名单设，手机名单里别的名字照旧、顺序不变；名单空了就删掉文件（同 dm_elysium.c list_set）。
    // 先写 .tmp 再改名，不会留下半份。返回改之前的样子，导入失败时用来还原；没有改动时返回 null
    // The Elysium list: set from the backup's list for the characters this import adds (characters); the phone's other names stay, in their order;
    // an empty list deletes the file (as dm_elysium.c list_set does). Written to .tmp and renamed, so no half list is left. Returns how it was before,
    // to restore it when the import fails; null when nothing changed
    private static ListBefore elysium(File root, File save, List<String> characters) throws IOException {
        if (characters.isEmpty()) return null;
        List<String> backup = readList(new File(root, ELYSIUM));
        File list = new File(save, ELYSIUM);
        List<String> phone = readList(list), out = new ArrayList<>();
        for (String n : phone) if (!characters.contains(n)) out.add(n);
        for (String n : characters) if (backup.contains(n)) out.add(n);
        if (out.equals(phone)) return null;
        ListBefore before = new ListBefore(list, list.isFile() ? Files.readAllBytes(list.toPath()) : null);
        if (out.isEmpty()) { Files.deleteIfExists(list.toPath()); return before; }
        StringBuilder text = new StringBuilder();
        for (String n : out) text.append(n).append('\n');
        File tmp = new File(list.getPath() + ".tmp");
        try {
            Files.write(tmp.toPath(), text.toString().getBytes(StandardCharsets.UTF_8));
            Files.move(tmp.toPath(), list.toPath(), StandardCopyOption.REPLACE_EXISTING);
        } finally { Files.deleteIfExists(tmp.toPath()); }
        return before;
    }

    // 名单文件逐行读（UTF-8，去掉行尾 \r，跳过空行）；没有文件就是空名单
    // A list file read line by line (UTF-8, a trailing \r removed, empty lines skipped); no file is an empty list
    private static List<String> readList(File f) throws IOException {
        List<String> out = new ArrayList<>();
        if (!f.isFile()) return out;
        for (String line : new String(Files.readAllBytes(f.toPath()), StandardCharsets.UTF_8).split("\n")) {
            if (line.endsWith("\r")) line = line.substring(0, line.length() - 1);
            if (!line.isEmpty()) out.add(line);
        }
        return out;
    }

    // 名单改之前的内容（null = 原来没有这个文件）
    // The list's contents before the change (null = the file did not exist)
    private static final class ListBefore {
        final File file; final byte[] bytes;
        ListBefore(File file, byte[] bytes) { this.file = file; this.bytes = bytes; }
        void restore() throws IOException { if (bytes == null) Files.deleteIfExists(file.toPath()); else Files.write(file.toPath(), bytes); }
    }

    // 这次安装的标识：files/save-transfer-id，第一次导出时生成（只在导出时写，平时不多出文件）；卸载时随 App 数据一起没了
    // This install's id: files/save-transfer-id, created on the first export (written only when exporting, so no extra file otherwise); it goes away
    // with the App's data on uninstall
    private static File idFile(File save) { return new File(save.getAbsoluteFile().getParentFile(), ID_FILE); }

    private static String installId(File save) throws IOException {
        File f = idFile(save);
        if (f.isFile()) { String s = new String(Files.readAllBytes(f.toPath()), StandardCharsets.US_ASCII).trim(); if (!s.isEmpty()) return s; }
        String id = UUID.randomUUID().toString();
        Files.write(f.toPath(), (id + "\n").getBytes(StandardCharsets.US_ASCII));
        return id;
    }

    // 备份是这台手机自己导出的：备份里的 export-source.txt 与本机的标识相同。没有标识（别的手机、旧版导出、手拷的存档）都当别的手机
    // The backup was exported by this phone: the backup's export-source.txt equals this phone's id. No id (another phone, an older export, saves
    // copied by hand) counts as another phone
    private static boolean fromThisPhone(File root, File save) throws IOException {
        File src = new File(root, SOURCE_FILE), id = idFile(save);
        if (!src.isFile() || !id.isFile()) return false;
        String a = new String(Files.readAllBytes(src.toPath()), StandardCharsets.US_ASCII).trim(), b = new String(Files.readAllBytes(id.toPath()), StandardCharsets.US_ASCII).trim();
        return !a.isEmpty() && a.equals(b);
    }

    private static void collect(File f, String rel, List<File> files, List<String> rels) throws IOException {
        if (f.isDirectory()) {
            File[] list = f.listFiles();
            if (list == null) throw new IOException("list " + f.getName());
            for (File c : list) collect(c, rel + "/" + c.getName(), files, rels);
        } else if (f.isFile()) { files.add(f); rels.add(rel); }
    }

    private static void le(ByteArrayOutputStream b, long v, int n) { for (int i = 0; i < n; i++) b.write((int) (v >>> (8 * i)) & 0xff); }

    private static String hex(byte[] d) { StringBuilder s = new StringBuilder(); for (byte x : d) s.append(String.format("%02x", x)); return s.toString(); }

    private static void append(StringBuilder b, String name) { if (b.length() > 0) b.append(", "); b.append(name); }

    // 文件夹里名字是「<文件夹名>.d2s」的那份存档，不分大小写（Download 本来就不分，files/save 分）；没有就是 null
    // The save in the folder named "<folder name>.d2s", ignoring case (Download ignores it anyway, files/save does not); null when there is none
    private static File characterFile(File dir) {
        File[] list = dir.listFiles();
        if (list == null) return null;
        String want = dir.getName() + ".d2s";
        for (File f : list) if (f.isFile() && f.getName().equalsIgnoreCase(want)) return f;
        return null;
    }

    private static boolean isCharacter(File dir) { return characterFile(dir) != null; }

    // 角色名 = 那份 .d2s 的文件名去掉扩展名，大小写照它
    // The character name = the .d2s file's name without the extension, with its capitalisation
    private static String characterName(File dir) {
        String n = characterFile(dir).getName();
        return n.substring(0, n.length() - ".d2s".length());
    }

    // 名字只和角色名差大小写的文件（zanna.key 之类）改成角色名的写法；同名的正确写法已经有了就不动
    // Files whose names differ from the character name only in case (zanna.key and so on) take the character name's spelling; left alone when
    // a file with the right spelling is already there
    private static void matchCase(File dir, String name) throws IOException {
        File[] list = dir.listFiles();
        if (list == null) return;
        String prefix = name.toLowerCase(Locale.ROOT) + ".";
        for (File f : list) {
            String n = f.getName();
            if (!n.toLowerCase(Locale.ROOT).startsWith(prefix) || n.startsWith(name + ".")) continue;
            File to = new File(dir, name + n.substring(name.length()));
            if (to.exists()) continue;
            if (!f.renameTo(to)) throw new IOException("rename " + n);
        }
    }

    // 编年史仓库侧文件：<共享仓库名>.swvault，名字同 dm_vault.c vault_name（ModernSharedStash… / SharedStash…）
    // The Chronicle stash side file: <shared stash name>.swvault, named as in dm_vault.c vault_name (ModernSharedStash... / SharedStash...)
    private static boolean isVault(File f) {
        String n = f.getName();
        return f.isFile() && n.endsWith(".swvault") && (n.startsWith("ModernSharedStash") || n.startsWith("SharedStash"));
    }

    private static boolean sameBytes(File a, File b) throws IOException { return Arrays.equals(Files.readAllBytes(a.toPath()), Files.readAllBytes(b.toPath())); }

    private static boolean isStash(File dir) {
        File[] inner = dir.getName().startsWith("ModernSharedStash") ? dir.listFiles() : null;
        if (inner != null) for (File f : inner) if (f.isFile() && f.getName().endsWith(".d2i")) return true;
        return false;
    }

    // 存档根：一个角色一个文件夹（<名字>/<名字>.d2s）、共享仓库文件夹（ModernSharedStash…/*.d2i）、游戏设置 Settings/ 或编年史仓库侧文件（*.swvault），有一样就算；
    // 导出那一层 <日期-时间>/ 往下找一层。只有 Settings/ 的也算存档（照「只在手机上还没有时才导」处理），不当成认不出
    // The saves root: one folder per character (<name>/<name>.d2s), a shared stash folder (ModernSharedStash.../*.d2i), the game settings Settings/ or a
    // Chronicle stash side file (*.swvault), any one of them is enough; one level further down for the <date-time>/ level of an export. A folder with only Settings/ counts as saves too
    // (handled by "only imported while the phone has none"), not as unrecognised
    // 电脑版的存档是平铺的（Zanna.d2s、Zanna.key…、ModernSharedStashSoftCoreV2.d2i、Settings.json、*.fltr 都在同一层），App 是一个角色一个文件夹。
    // 导入前先把平铺的整理成 App 的样子（save-import 本层，或它唯一的子文件夹，比如整个拷进来的 Diablo II Resurrected/）：<名字>.d2s 与同名的其它文件
    // 进 <名字>/；共享仓库的 .d2i 进同名文件夹；Settings.json、lootfilter.json、*.fltr 进 Settings/（已经有 Settings/ 就不动这几个）。不覆盖已有的文件。
    // #281：玩家照电脑的样子放，共享仓库那份散着，导入不认，整个仓库没进来。
    // PC saves are flat (Zanna.d2s, Zanna.key..., ModernSharedStashSoftCoreV2.d2i, Settings.json, *.fltr on one level); the App keeps one folder per
    // character. Before importing, a flat layout is arranged the App's way (in save-import itself, or in its only subfolder, such as a copied
    // Diablo II Resurrected/): <name>.d2s and the files of the same name go into <name>/; a shared stash .d2i into a folder of its own name;
    // Settings.json, lootfilter.json and *.fltr into Settings/ (left where they are when Settings/ already exists). Existing files are never
    // overwritten. #281: the player laid the files out as on the PC, the loose shared stash was not recognised, and none of it came in.
    static void arrangePcLayout(File in) throws IOException {
        arrangeFlat(in);
        if (looksLikeSaves(in)) return;
        File[] list = in.listFiles();
        if (list == null) return;
        File only = null; int dirs = 0;
        for (File c : list) if (c.isDirectory()) { dirs++; only = c; }
        if (dirs == 1) arrangeFlat(only);
    }

    private static void arrangeFlat(File dir) throws IOException {
        File[] list = dir.listFiles();
        if (list == null) return;
        for (File f : list) {
            String n = f.getName();
            if (!f.isFile() || !n.toLowerCase(Locale.ROOT).endsWith(".d2s")) continue;
            String base = n.substring(0, n.length() - ".d2s".length());
            File to = new File(dir, base);
            if (to.exists() && !to.isDirectory()) continue;
            if (!to.isDirectory() && !to.mkdirs()) throw new IOException("mkdir " + base);
            for (File g : list) if (g.isFile() && g.getName().regionMatches(true, 0, base + ".", 0, base.length() + 1)) moveFile(g, new File(to, g.getName()));
        }
        for (File f : list) {
            String n = f.getName();
            if (!f.isFile() || !n.endsWith(".d2i") || !(n.startsWith("ModernSharedStash") || n.startsWith("SharedStash"))) continue;
            File to = new File(dir, n.substring(0, n.length() - ".d2i".length()));
            if (to.exists() && !to.isDirectory()) continue;
            if (!to.isDirectory() && !to.mkdirs()) throw new IOException("mkdir " + to.getName());
            moveFile(f, new File(to, n));
        }
        File settings = new File(dir, "Settings");
        if (!settings.exists() && new File(dir, "Settings.json").isFile()) {
            if (!settings.mkdirs()) throw new IOException("mkdir Settings");
            for (File f : list) {
                String n = f.getName();
                if (f.isFile() && (n.equals("Settings.json") || n.equals("lootfilter.json") || n.endsWith(".fltr"))) moveFile(f, new File(settings, n));
            }
        }
    }

    // 挪一个文件：先改名，改不了就拷过去再删原处；目标已在就不动
    // Move one file: rename first, and when that is refused copy it over and delete the original; left alone when the target exists
    private static void moveFile(File from, File to) throws IOException {
        if (!from.isFile() || to.exists()) return;
        if (from.renameTo(to)) return;
        Files.copy(from.toPath(), to.toPath());
        if (!from.delete()) throw new IOException("delete " + from.getName());
    }

    static File savesRoot(File dir) {
        if (looksLikeSaves(dir)) return dir;
        File[] list = dir.listFiles();
        if (list == null) return null;
        File only = null; int dirs = 0;
        for (File c : list) if (c.isDirectory()) { dirs++; only = c; }
        return dirs == 1 && looksLikeSaves(only) ? only : null;
    }

    private static boolean looksLikeSaves(File dir) {
        File[] list = dir.listFiles();
        if (list == null) return false;
        for (File c : list) if (isVault(c) || c.isDirectory() && (isCharacter(c) || isStash(c) || c.getName().equals("Settings"))) return true;
        return false;
    }

    private static boolean hasFiles(File dir) {
        File[] list = dir.listFiles();
        if (list == null) return false;
        for (File c : list) if (c.isFile() || hasFiles(c)) return true;
        return false;
    }

    // 拷到 <目标>.part、写上来源标识再改名：中途失败不留半份 | Copy to <target>.part, write the source id, then rename: a failure halfway leaves no half copy
    private static void copyComplete(File from, File to, String source) throws IOException {
        File part = new File(to.getPath() + ".part");
        deleteTree(part);
        copyTree(from, part, new byte[1 << 16]);
        Files.write(new File(part, SOURCE_FILE).toPath(), (source + "\n").getBytes(StandardCharsets.US_ASCII));
        File parent = to.getParentFile();
        if (parent != null && !parent.isDirectory() && !parent.mkdirs()) throw new IOException("mkdir " + parent.getName());
        try { moveDir(part, to); } catch (IOException e) { try { deleteTree(part); } catch (IOException ignored) { } throw e; }
    }

    // 只给单测用：置位后 moveDir 当作改名被拒，走拷贝那条路
    // For the unit test only: when set, moveDir treats the rename as refused and takes the copy path
    static boolean refuseRenameForTest;

    // 把文件夹挪到位（都在 Download 下：导出那份，以及 save-import 改成 .done / .rejected）。先 File.renameTo；被拒时用 Files.move 再试一次，
    // 好拿到系统给的原因；还不行就整份拷过去，拷完删掉原处。#281：三星 Android 17 的 Download 里改文件夹名被拒，导出拷好的整份被扔掉。
    // 拷到一半出错：删掉拷了一半的目标、原处不动，再报错，错误里带改名被拒的原因。拷完删原处失败不算失败（挪到位的那份已经齐了）。
    // Move a folder into place (all in Download: the export copy, and save-import becoming .done / .rejected). File.renameTo first; when it is
    // refused, try Files.move once more to get the system's reason; if that fails too, copy the whole folder over and delete the original afterwards.
    // #281: on a Samsung with Android 17, renaming a folder in Download is refused, and the finished export copy was thrown away.
    // If the copy fails halfway, the half-copied target is deleted, the original is left as it was, and the error (with the reason the rename was
    // refused) is thrown. Failing to delete the original after a complete copy is not a failure (the moved copy is already whole).
    static void moveDir(File from, File to) throws IOException {
        if (!refuseRenameForTest && from.renameTo(to)) return;
        String why;
        try {
            if (refuseRenameForTest) throw new IOException("refused (test)");
            Files.move(from.toPath(), to.toPath());
            return;
        } catch (IOException e) { why = reason(e); }
        try {
            copyTree(from, to, new byte[1 << 16]);
        } catch (IOException e) {
            try { deleteTree(to); } catch (IOException ignored) { }
            throw new IOException("rename " + to.getName() + " (" + why + "); copy: " + reason(e));
        }
        try { deleteTree(from); } catch (IOException ignored) { }
    }

    private static File unused(File f) {
        File t = f;
        for (int i = 2; t.exists() || new File(t.getPath() + ".part").exists(); i++) t = new File(f.getPath() + "-" + i);
        return t;
    }

    private static void copyTree(File from, File to, byte[] buffer) throws IOException {
        if (from.isDirectory()) {
            if (!to.isDirectory() && !to.mkdirs()) throw new IOException("mkdir " + to.getName());
            File[] list = from.listFiles();
            if (list == null) throw new IOException("list " + from.getName());
            for (File c : list) copyTree(c, new File(to, c.getName()), buffer);
            return;
        }
        try (InputStream in = new FileInputStream(from); OutputStream out = new FileOutputStream(to)) {
            for (int n; (n = in.read(buffer)) > 0; ) out.write(buffer, 0, n);
        }
    }

    private static void deleteTree(File f) throws IOException {
        File[] list = f.isDirectory() ? f.listFiles() : null;
        if (list != null) for (File c : list) deleteTree(c);
        if (f.exists() && !f.delete()) throw new IOException("delete " + f.getName());
    }

    private static String reason(IOException e) { return e.getMessage() == null ? e.toString() : e.getMessage(); }
}
