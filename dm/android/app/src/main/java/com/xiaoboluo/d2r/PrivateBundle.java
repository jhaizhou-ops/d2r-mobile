// 校验并暂存由用户自有文件生成的安卓私人资源包。
// Verify and stage a private Android bundle generated from the user's own files.
package com.xiaoboluo.d2r;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.Enumeration;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;

final class PrivateBundle {
    interface Progress { void percent(int percent); }

    private static final long MANIFEST_LIMIT = 4L * 1024 * 1024;
    private static final long TOTAL_LIMIT = 20L * 1024 * 1024 * 1024;
    private static final long SPACE_MARGIN = 128L * 1024 * 1024;
    private static final String MANIFEST = "manifest.tsv";
    private static final String COMPLETE = ".complete";

    private static final class Item {
        final String path, hash;
        final long size;
        Item(String path, long size, String hash) { this.path = path; this.size = size; this.hash = hash; }
    }

    private static MessageDigest sha256() {
        try { return MessageDigest.getInstance("SHA-256"); }
        catch (NoSuchAlgorithmException e) { throw new AssertionError(e); }
    }

    private static String hex(byte[] bytes) {
        StringBuilder text = new StringBuilder(bytes.length * 2);
        for (byte b : bytes) text.append(String.format(java.util.Locale.ROOT, "%02x", b & 255));
        return text.toString();
    }

    private static byte[] readManifest(ZipFile zip) throws IOException {
        ZipEntry entry = zip.getEntry(MANIFEST);
        if (entry == null || entry.isDirectory() || entry.getSize() < 1 || entry.getSize() > MANIFEST_LIMIT)
            throw new IOException("missing or oversized bundle manifest");
        try (InputStream in = zip.getInputStream(entry); ByteArrayOutputStream out = new ByteArrayOutputStream()) {
            byte[] buf = new byte[8192];
            int n;
            while ((n = in.read(buf)) != -1) {
                if (out.size() + n > MANIFEST_LIMIT) throw new IOException("oversized bundle manifest");
                out.write(buf, 0, n);
            }
            return out.toByteArray();
        }
    }

    private static boolean validPath(String path) {
        if (!(path.startsWith("data/") || path.startsWith("android/")) || !path.matches("[A-Za-z0-9._+/-]+"))
            return false;
        for (String part : path.split("/", -1)) {
            String lower = part.toLowerCase(java.util.Locale.ROOT);
            if (part.isEmpty() || part.equals(".") || part.equals("..") || lower.equals("prod.keys")
                    || lower.equals("title.keys") || lower.equals("save") || lower.equals("save.work")
                    || lower.equals("env") || lower.equals("sw_custom.txt") || lower.endsWith(".keys")
                    || lower.endsWith(".key") || lower.endsWith(".pem") || lower.endsWith(".keystore")) return false;
        }
        return true;
    }

    private static List<Item> parse(ZipFile zip, byte[] bytes, String product) throws IOException {
        String[] lines = new String(bytes, StandardCharsets.UTF_8).split("\n", -1);
        if (lines.length < 3 || !lines[0].equals("D2R-BUNDLE\t1\t" + product) || !lines[lines.length - 1].isEmpty())
            throw new IOException("bundle product or manifest format mismatch");
        Set<String> names = new HashSet<>();
        List<Item> items = new ArrayList<>();
        long total = 0;
        for (int i = 1; i < lines.length - 1; i++) {
            String[] fields = lines[i].split("\t", -1);
            if (fields.length != 3 || !validPath(fields[0]) || !names.add(fields[0]) || !fields[2].matches("[0-9a-f]{64}"))
                throw new IOException("invalid or duplicate bundle path");
            long size;
            try { size = Long.parseLong(fields[1]); }
            catch (NumberFormatException e) { throw new IOException("invalid bundle size", e); }
            if (size < 0 || size > TOTAL_LIMIT - total) throw new IOException("bundle size exceeds limit");
            total += size;
            ZipEntry entry = zip.getEntry(fields[0]);
            if (entry == null || entry.isDirectory() || entry.getSize() != size) throw new IOException("missing or wrong-size bundle file: " + fields[0]);
            items.add(new Item(fields[0], size, fields[2]));
        }
        if (!names.contains("data/.build.config") || !names.contains("data/00-00000001.data")
                || !names.contains("android/pack_info.txt") || !names.contains("android/derived.tsv"))
            throw new IOException("bundle is missing required files");
        for (String group : new String[] {"00", "01", "02", "03", "04", "05", "17"}) {
            int count = group.equals("00") ? 6 : 2;
            for (int i = 1; i <= count; i++) {
                String name = String.format(java.util.Locale.ROOT, "data/%s-%08d.data", group, i);
                if (!names.contains(name)) throw new IOException("bundle is missing required file: " + name);
            }
        }
        Set<String> zipNames = new HashSet<>();
        Enumeration<? extends ZipEntry> entries = zip.entries();
        while (entries.hasMoreElements()) {
            String name = entries.nextElement().getName();
            if (!zipNames.add(name) || !(name.equals(MANIFEST) || names.contains(name)))
                throw new IOException("unexpected or duplicate archive entry: " + name);
        }
        if (zipNames.size() != names.size() + 1) throw new IOException("archive entry count mismatch");
        return items;
    }

    private static void removePart(File f) throws IOException {
        if (java.nio.file.Files.isSymbolicLink(f.toPath())) {
            if (!f.delete()) throw new IOException("cannot remove partial symlink");
            return;
        }
        if (f.isDirectory()) {
            File[] children = f.listFiles();
            if (children == null) throw new IOException("cannot list partial bundle");
            for (File child : children) removePart(child);
        }
        if (f.exists() && !f.delete()) throw new IOException("cannot remove partial bundle");
    }

    private static boolean complete(File dir, String id, List<Item> items, Progress progress) throws IOException {
        File marker = new File(dir, COMPLETE);
        if (!marker.isFile() || java.nio.file.Files.isSymbolicLink(marker.toPath())) return false;
        byte[] content = new byte[64];
        try (InputStream in = new FileInputStream(marker)) {
            int done = 0, n;
            while (done < content.length && (n = in.read(content, done, content.length - done)) != -1) done += n;
            if (done != content.length || in.read() != -1) return false;
        }
        if (!id.equals(new String(content, StandardCharsets.US_ASCII))) return false;
        long total = 0, done = 0;
        for (Item item : items) total += item.size;
        for (Item item : items) {
            File file = new File(dir, item.path);
            File component = dir;
            for (String name : item.path.split("/")) {
                component = new File(component, name);
                if (java.nio.file.Files.isSymbolicLink(component.toPath())) return false;
            }
            if (!file.isFile() || file.length() != item.size) return false;
            MessageDigest digest = sha256();
            try (InputStream in = new FileInputStream(file)) {
                byte[] buffer = new byte[1024 * 1024];
                int n;
                while ((n = in.read(buffer)) != -1) {
                    digest.update(buffer, 0, n);
                    done += n;
                    progress.percent((int)(done * 100 / Math.max(1, total)));
                }
            }
            if (!hex(digest.digest()).equals(item.hash)) return false;
        }
        return true;
    }

    static File prepare(File archive, File storage, String product, Progress progress) throws IOException {
        try (ZipFile zip = new ZipFile(archive)) {
            byte[] manifest = readManifest(zip);
            List<Item> items = parse(zip, manifest, product);
            String id = hex(sha256().digest(manifest));
            File parent = new File(storage, "private-bundles");
            if (java.nio.file.Files.isSymbolicLink(parent.toPath())) throw new IOException("bundle directory is a symlink");
            if (!parent.isDirectory() && !parent.mkdirs()) throw new IOException("cannot create bundle directory");
            File ready = new File(parent, id);
            if (java.nio.file.Files.isSymbolicLink(ready.toPath())) throw new IOException("staged bundle is a symlink");
            if (ready.exists()) {
                if (!complete(ready, id, items, progress)) throw new IOException("previously staged bundle is incomplete or damaged");
                return ready;
            }
            long total = 0, runtime = 0;
            for (Item item : items) { total += item.size; if (item.path.startsWith("android/")) runtime += item.size; }
            if (parent.getUsableSpace() < total + runtime + SPACE_MARGIN) throw new IOException("insufficient free storage for bundle staging");
            File part = new File(parent, id + ".part");
            if (part.exists() || java.nio.file.Files.isSymbolicLink(part.toPath())) removePart(part);
            if (!part.mkdir()) throw new IOException("cannot create staging directory");
            long done = 0;
            byte[] buffer = new byte[1024 * 1024];
            for (Item item : items) {
                File target = new File(part, item.path), targetParent = target.getParentFile();
                if (!targetParent.isDirectory() && !targetParent.mkdirs()) throw new IOException("cannot create bundle subdirectory");
                MessageDigest digest = sha256();
                long written = 0;
                try (InputStream in = zip.getInputStream(zip.getEntry(item.path)); FileOutputStream out = new FileOutputStream(target)) {
                    int n;
                    while ((n = in.read(buffer)) != -1) {
                        written += n;
                        if (written > item.size) throw new IOException("bundle file exceeds declared size: " + item.path);
                        out.write(buffer, 0, n);
                        digest.update(buffer, 0, n);
                        done += n;
                        progress.percent((int)(done * 100 / Math.max(1, total)));
                    }
                }
                if (written != item.size || !hex(digest.digest()).equals(item.hash)) throw new IOException("bundle checksum mismatch: " + item.path);
            }
            try (FileOutputStream out = new FileOutputStream(new File(part, COMPLETE))) {
                out.write(id.getBytes(StandardCharsets.US_ASCII));
                out.getFD().sync();
            }
            if (!part.renameTo(ready)) throw new IOException("cannot commit staged bundle");
            return ready;
        }
    }
}
