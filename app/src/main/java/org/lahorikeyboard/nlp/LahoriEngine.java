/*
 * Lahori Keyboard - suggestion engine
 * Part of a modified version of FlorisBoard (Apache License 2.0). This file is new.
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at http://www.apache.org/licenses/LICENSE-2.0
 */

package org.lahorikeyboard.nlp;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.Reader;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

/**
 * Suggests the spellings Lahoris actually use, from one mixed dictionary of Roman Urdu, English and
 * Punjabi words built from lahori/data/frequency_table.csv (see lahori/tools/build_dictionary.py).
 *
 * <p>Rules that keep it from "forcing one language":
 * <ul>
 *   <li>Any word in the dictionary is correct, whatever language it is from ("hai", "main", "kr",
 *       "tusi" are never treated as English typos).</li>
 *   <li>A spelling variant the user typed ("kia") is kept; other variants ("kya") are only offered
 *       when the typed word is not in the dictionary.</li>
 *   <li>A fix is marked for auto-commit only when the typed word is unknown, at least 3 letters,
 *       and one known word is a clear winner. Fixes from test rounds can switch this off per word.</li>
 * </ul>
 *
 * <p>Privacy: this class only reads the dictionary. It never writes, logs or sends anything the
 * user types. Words the user removes with a long-press are kept in memory for the session only.
 *
 * <p>Pure Java with no Android imports, so the same code runs in the keyboard and in
 * lahori/tools/check.py on a laptop. Kept Java 8 compatible for Android minSdk 26.
 */
public final class LahoriEngine {

    /** One spelling from the frequency table. */
    public static final class Entry {
        /** Spelling as shown to the user (usually lowercase; proper nouns may keep capitals). */
        public final String display;
        /** Lowercase lookup key. */
        public final String key;
        public final long count;
        /** Comma-separated language tags, e.g. "ur", "en,ur", "pa". */
        public final String langs;
        /** Word group: all spellings of the same word share it (kya, kia, kiya -> "kya"). */
        public final String group;
        public final boolean offensive;
        final String skeleton;

        Entry(String display, long count, String langs, String group, boolean offensive) {
            this.display = display;
            this.key = norm(display);
            this.count = count;
            this.langs = langs;
            this.group = group.isEmpty() ? this.key : group;
            this.offensive = offensive;
            this.skeleton = skeleton(this.key);
        }
    }

    /** One suggestion for the suggestion strip. */
    public static final class Suggestion {
        public final String text;
        /** 0.0 to 1.0. */
        public final double confidence;
        /** True only for a confident fix of an unknown word (shown bold in FlorisBoard). */
        public final boolean autoCommit;
        /** "typed", "fix", "complete" or "variant". */
        public final String kind;
        public final String langs;
        /** Edit distance for fixes, 0 otherwise. Used by tests. */
        public final double distance;

        Suggestion(String text, double confidence, boolean autoCommit, String kind, String langs, double distance) {
            this.text = text;
            this.confidence = confidence;
            this.autoCommit = autoCommit;
            this.kind = kind;
            this.langs = langs;
            this.distance = distance;
        }

        @Override
        public String toString() {
            return text + (autoCommit ? "*" : "") + " [" + kind + ", " + langs + ", conf "
                + String.format(Locale.ROOT, "%.2f", confidence) + "]";
        }
    }

    // ---- loaded data (not changed after load, except sessionRemoved) ----
    private final HashMap<String, Entry> byKey = new HashMap<String, Entry>();
    private String[] sortedKeys = new String[0];
    private final HashMap<Integer, ArrayList<Entry>> byLength = new HashMap<Integer, ArrayList<Entry>>();
    private final HashMap<String, ArrayList<Entry>> bySkeleton = new HashMap<String, ArrayList<Entry>>();
    private final HashSet<String> noAutoPairs = new HashSet<String>();
    private final HashSet<String> noAutoFrom = new HashSet<String>();
    private final HashSet<String> noAutoTo = new HashSet<String>();
    private final Map<String, String> meta = new LinkedHashMap<String, String>();
    private final List<String> loadWarnings = new ArrayList<String>();
    private final Set<String> sessionRemoved = Collections.synchronizedSet(new HashSet<String>());
    private final Set<String> sessionNoAuto = Collections.synchronizedSet(new HashSet<String>());
    private boolean autocorrectOn = true;
    private long minAutoCount = 1;
    private double logMax = 1.0;

    private LahoriEngine() {
    }

    // =====================================================================================
    // Loading
    // =====================================================================================

    /**
     * Reads the dictionary written by build_dictionary.py. Format (tab-separated, UTF-8):
     * <pre>
     * #meta  key  value
     * W      word  count  langs  group  flags     (flags: "o" = possibly offensive)
     * N      from  to                             (never auto-commit from -> to; "*" = any)
     * </pre>
     */
    public static LahoriEngine load(Reader reader) throws IOException {
        LahoriEngine e = new LahoriEngine();
        BufferedReader br = reader instanceof BufferedReader ? (BufferedReader) reader : new BufferedReader(reader);
        String line;
        int lineNo = 0;
        long maxCount = 1;
        while ((line = br.readLine()) != null) {
            lineNo++;
            if (lineNo == 1 && line.startsWith("﻿")) line = line.substring(1);
            if (line.trim().isEmpty()) continue;
            String[] f = line.split("\t", -1);
            if (f[0].equals("#meta")) {
                if (f.length >= 3) e.meta.put(f[1].trim(), f[2].trim());
            } else if (f[0].startsWith("#")) {
                continue;
            } else if (f[0].equals("W")) {
                if (f.length < 3 || f[1].trim().isEmpty()) {
                    e.loadWarnings.add("line " + lineNo + ": word row needs word and count");
                    continue;
                }
                long count;
                try {
                    count = Long.parseLong(f[2].trim());
                } catch (NumberFormatException ex) {
                    e.loadWarnings.add("line " + lineNo + ": bad count '" + f[2] + "'");
                    continue;
                }
                String langs = f.length > 3 ? f[3].trim() : "";
                String group = f.length > 4 ? norm(f[4]) : "";
                boolean offensive = f.length > 5 && f[5].contains("o");
                Entry entry = new Entry(f[1].trim(), Math.max(count, 0), langs, group, offensive);
                if (e.byKey.containsKey(entry.key)) {
                    e.loadWarnings.add("line " + lineNo + ": duplicate word '" + entry.key + "' ignored");
                    continue;
                }
                e.byKey.put(entry.key, entry);
                maxCount = Math.max(maxCount, entry.count);
            } else if (f[0].equals("N")) {
                if (f.length < 3) {
                    e.loadWarnings.add("line " + lineNo + ": no-autocorrect row needs from and to");
                    continue;
                }
                String from = norm(f[1]);
                String to = norm(f[2]);
                if (from.equals("*") && to.equals("*")) e.autocorrectOn = false;
                else if (to.equals("*")) e.noAutoFrom.add(from);
                else if (from.equals("*")) e.noAutoTo.add(to);
                else e.noAutoPairs.add(from + "\t" + to);
            } else {
                e.loadWarnings.add("line " + lineNo + ": unknown row type '" + f[0] + "'");
            }
        }
        String ac = e.meta.get("autocorrect");
        if (ac != null && (ac.equalsIgnoreCase("off") || ac.equals("0") || ac.equalsIgnoreCase("false"))) {
            e.autocorrectOn = false;
        }
        String mac = e.meta.get("min_autocorrect_count");
        if (mac != null) {
            try {
                e.minAutoCount = Long.parseLong(mac);
            } catch (NumberFormatException ex) {
                e.loadWarnings.add("meta min_autocorrect_count is not a number");
            }
        }
        e.logMax = Math.log(maxCount + 1.0);
        e.index();
        return e;
    }

    private void index() {
        sortedKeys = byKey.keySet().toArray(new String[0]);
        Arrays.sort(sortedKeys);
        for (Entry entry : byKey.values()) {
            Integer len = entry.key.length();
            ArrayList<Entry> l = byLength.get(len);
            if (l == null) byLength.put(len, l = new ArrayList<Entry>());
            l.add(entry);
            if (entry.skeleton.length() >= 2) {
                ArrayList<Entry> s = bySkeleton.get(entry.skeleton);
                if (s == null) bySkeleton.put(entry.skeleton, s = new ArrayList<Entry>());
                s.add(entry);
            }
        }
    }

    // =====================================================================================
    // Public API
    // =====================================================================================

    public int size() {
        return byKey.size();
    }

    public Map<String, String> meta() {
        return Collections.unmodifiableMap(meta);
    }

    public List<String> loadWarnings() {
        return Collections.unmodifiableList(loadWarnings);
    }

    /** True if the dictionary was built from the sample table, not the real frequency table. */
    public boolean isSample() {
        return "1".equals(meta.get("sample"));
    }

    public boolean isKnown(String word) {
        return byKey.containsKey(norm(word));
    }

    public Entry entry(String word) {
        return byKey.get(norm(word));
    }

    /** All spellings, for FlorisBoard's glide typing. */
    public List<String> words() {
        ArrayList<String> out = new ArrayList<String>(byKey.size());
        for (Entry e : byKey.values()) out.add(e.display);
        return out;
    }

    /** Frequency between 0.0 and 1.0 (log scale), 0.0 if unknown. */
    public double frequency(String word) {
        Entry e = byKey.get(norm(word));
        return e == null ? 0.0 : freqNorm(e);
    }

    /** Hide a suggestion until the keyboard restarts (long-press "remove"). Not saved anywhere. */
    public void removeForSession(String word) {
        sessionRemoved.add(norm(word));
    }

    /**
     * The user deleted a fix the keyboard had just applied automatically: never apply this word
     * automatically again until the keyboard restarts. Still offered in the bar. Not saved anywhere.
     */
    public void noAutoCommitForSession(String word) {
        sessionNoAuto.add(norm(word));
    }

    /**
     * Suggestions for the word being typed.
     *
     * @param typed          the current word (composing text)
     * @param max            maximum number of suggestions
     * @param allowOffensive false to hide words flagged "o"
     */
    public List<Suggestion> suggest(String typed, int max, boolean allowOffensive) {
        ArrayList<Suggestion> out = new ArrayList<Suggestion>();
        if (typed == null || max <= 0) return out;
        String raw = typed.trim();
        String k = norm(raw);
        if (k.isEmpty() || !hasLetter(k)) return out;

        LinkedHashMap<String, Suggestion> result = new LinkedHashMap<String, Suggestion>();
        Entry exact = byKey.get(k);
        List<Entry> completions = completions(k, allowOffensive, 6);

        if (exact != null) {
            // Known word in any language: keep what they typed, then offer completions.
            result.put(k, new Suggestion(raw, 1.0, false, "typed", exact.langs, 0));
            if (!exact.display.equals(raw) && !exact.display.equals(exact.key) && !isAllCaps(raw)) {
                // Proper noun typed in lowercase (lahore): also offer the table's spelling (Lahore).
                result.put(k + "\tcase", new Suggestion(exact.display, 0.9, false, "complete", exact.langs, 0));
            }
            addCompletions(result, completions, raw);
        } else if (!completions.isEmpty()) {
            // A prefix of known words, so they may still be typing: nothing is marked bold. Close fixes
            // (teh -> the) compete with completions (teh -> tehreek) on one score; a completion pays a
            // small penalty for the letters still missing.
            final ArrayList<Object[]> ranked = new ArrayList<Object[]>();
            for (Entry e : completions) ranked.add(new Object[]{e, freqNorm(e) - 0.4, null});
            List<Fix> fixes = fixes(k, allowOffensive);
            for (int i = 0; i < fixes.size() && i < 3; i++) {
                Fix f = fixes.get(i);
                ranked.add(new Object[]{f.entry, f.score, f});
            }
            Collections.sort(ranked, new Comparator<Object[]>() {
                @Override
                public int compare(Object[] a, Object[] b) {
                    int c = Double.compare((Double) b[1], (Double) a[1]);
                    return c != 0 ? c : ((Entry) a[0]).key.compareTo(((Entry) b[0]).key);
                }
            });
            for (Object[] r : ranked) {
                Entry e = (Entry) r[0];
                if (result.containsKey(e.key)) continue;
                Fix f = (Fix) r[2];
                result.put(e.key, f != null
                    ? new Suggestion(applyCase(raw, e.display), fixConfidence(f), false, "fix", e.langs, f.dist)
                    : new Suggestion(applyCase(raw, e.display), 0.3 + 0.6 * freqNorm(e), false, "complete", e.langs, 0));
            }
        } else {
            List<Fix> fixes = fixes(k, allowOffensive);
            boolean auto = !fixes.isEmpty() && canAutoCommit(raw, k, fixes);
            for (int i = 0; i < fixes.size() && i < 4; i++) {
                Fix f = fixes.get(i);
                if (result.containsKey(f.entry.key)) continue;
                result.put(f.entry.key, new Suggestion(applyCase(raw, f.entry.display), fixConfidence(f),
                    i == 0 && auto, "fix", f.entry.langs, f.dist));
            }
            for (Entry v : variants(k, allowOffensive)) {
                if (result.containsKey(v.key)) continue;
                result.put(v.key, new Suggestion(applyCase(raw, v.display), 0.25 + 0.25 * freqNorm(v),
                    false, "variant", v.langs, 0));
            }
        }
        for (Suggestion s : result.values()) {
            if (out.size() >= max) break;
            out.add(s);
        }
        return out;
    }

    /** Spell check: null if the word is fine, otherwise suggested corrections (may be empty). */
    public List<String> spell(String word, int max) {
        String raw = word == null ? "" : word.trim();
        String k = norm(raw);
        if (k.length() <= 1 || !hasLetter(k) || hasDigit(k) || isAllCaps(raw) || byKey.containsKey(k)) {
            return null;
        }
        List<Fix> fixes = fixes(k, false);
        if (fixes.isEmpty()) {
            // Unknown word with nothing close (a name, new slang): do not nag.
            return null;
        }
        ArrayList<String> out = new ArrayList<String>();
        for (int i = 0; i < fixes.size() && out.size() < max; i++) {
            out.add(applyCase(raw, fixes.get(i).entry.display));
        }
        return out;
    }

    // =====================================================================================
    // Completions, fixes, variants
    // =====================================================================================

    private List<Entry> completions(String prefix, boolean allowOffensive, int limit) {
        ArrayList<Entry> found = new ArrayList<Entry>();
        int i = Arrays.binarySearch(sortedKeys, prefix);
        if (i < 0) i = -i - 1;
        for (; i < sortedKeys.length && sortedKeys[i].startsWith(prefix); i++) {
            if (sortedKeys[i].equals(prefix)) continue;
            Entry e = byKey.get(sortedKeys[i]);
            if (usable(e, allowOffensive)) found.add(e);
        }
        Collections.sort(found, BY_COUNT_DESC);
        return found.size() > limit ? new ArrayList<Entry>(found.subList(0, limit)) : found;
    }

    private void addCompletions(LinkedHashMap<String, Suggestion> result, List<Entry> completions, String raw) {
        for (Entry e : completions) {
            if (result.containsKey(e.key)) continue;
            result.put(e.key, new Suggestion(applyCase(raw, e.display), 0.3 + 0.6 * freqNorm(e), false,
                "complete", e.langs, 0));
        }
    }

    private static final class Fix {
        final Entry entry;
        final double dist;
        final double score;

        Fix(Entry entry, double dist, double score) {
            this.entry = entry;
            this.dist = dist;
            this.score = score;
        }
    }

    /** Largest edit distance allowed for a word of this length. */
    static double maxDistance(int len) {
        if (len <= 2) return 0;
        if (len <= 4) return 1.0;
        if (len <= 7) return 1.6;
        return 2.2;
    }

    private List<Fix> fixes(String k, boolean allowOffensive) {
        ArrayList<Fix> found = new ArrayList<Fix>();
        double maxDist = maxDistance(k.length());
        if (maxDist <= 0) return found;
        int spread = 3;
        for (int len = Math.max(1, k.length() - spread); len <= k.length() + spread; len++) {
            ArrayList<Entry> bucket = byLength.get(len);
            if (bucket == null) continue;
            for (Entry e : bucket) {
                if (!usable(e, allowOffensive)) continue;
                double d = distance(k, e.key, maxDist);
                if (d <= maxDist) found.add(new Fix(e, d, freqNorm(e) - 0.8 * d));
            }
        }
        Collections.sort(found, new Comparator<Fix>() {
            @Override
            public int compare(Fix a, Fix b) {
                int c = Double.compare(b.score, a.score);
                return c != 0 ? c : a.entry.key.compareTo(b.entry.key);
            }
        });
        // Drop fixes that are much further away than the closest one (yaarr -> "aa").
        double closest = Double.MAX_VALUE;
        for (Fix f : found) closest = Math.min(closest, f.dist);
        ArrayList<Fix> kept = new ArrayList<Fix>();
        for (Fix f : found) if (f.dist <= closest + 0.6) kept.add(f);
        return kept;
    }

    /** Spellings with the same consonant skeleton (acha / achha / accha), most common first. */
    private List<Entry> variants(String k, boolean allowOffensive) {
        ArrayList<Entry> out = new ArrayList<Entry>();
        if (k.length() < 3) return out;
        ArrayList<Entry> same = bySkeleton.get(skeleton(k));
        if (same == null) return out;
        for (Entry e : same) if (usable(e, allowOffensive)) out.add(e);
        Collections.sort(out, BY_COUNT_DESC);
        return out.size() > 3 ? new ArrayList<Entry>(out.subList(0, 3)) : out;
    }

    private boolean canAutoCommit(String raw, String k, List<Fix> fixes) {
        if (!autocorrectOn) return false;
        if (k.length() < 3 || hasDigit(k) || isAllCaps(raw)) return false;
        Fix best = fixes.get(0);
        if (best.dist > 1.0 || best.entry.count < minAutoCount) return false;
        if (noAutoFrom.contains(k) || noAutoTo.contains(best.entry.key) || sessionNoAuto.contains(best.entry.key)
            || noAutoPairs.contains(k + "\t" + best.entry.key)) {
            return false;
        }
        if (fixes.size() > 1) {
            Fix second = fixes.get(1);
            boolean clearlyCloser = second.dist >= best.dist + 0.3;
            boolean clearlyMoreCommon = best.entry.count >= 3 * second.entry.count;
            if (!clearlyCloser && !clearlyMoreCommon) return false;
        }
        return true;
    }

    private boolean usable(Entry e, boolean allowOffensive) {
        return (allowOffensive || !e.offensive) && !sessionRemoved.contains(e.key);
    }

    private double freqNorm(Entry e) {
        return logMax <= 0 ? 0 : Math.log(e.count + 1.0) / logMax;
    }

    private static double fixConfidence(Fix f) {
        double closeness = 1.0 - f.dist / 3.0;
        return Math.max(0.05, Math.min(0.95, closeness * 0.9));
    }

    private static final Comparator<Entry> BY_COUNT_DESC = new Comparator<Entry>() {
        @Override
        public int compare(Entry a, Entry b) {
            int c = Long.compare(b.count, a.count);
            return c != 0 ? c : a.key.compareTo(b.key);
        }
    };

    // =====================================================================================
    // Text helpers
    // =====================================================================================

    static String norm(String s) {
        return s == null ? "" : s.trim().toLowerCase(Locale.ROOT);
    }

    private static boolean isVowel(char c) {
        return c == 'a' || c == 'e' || c == 'i' || c == 'o' || c == 'u' || c == 'y';
    }

    private static boolean hasLetter(String s) {
        for (int i = 0; i < s.length(); i++) if (Character.isLetter(s.charAt(i))) return true;
        return false;
    }

    private static boolean hasDigit(String s) {
        for (int i = 0; i < s.length(); i++) if (Character.isDigit(s.charAt(i))) return true;
        return false;
    }

    private static boolean isAllCaps(String s) {
        int letters = 0;
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (Character.isLetter(c)) {
                letters++;
                if (!Character.isUpperCase(c)) return false;
            }
        }
        return letters > 1;
    }

    /** Copies the user's capitalisation onto a suggestion. */
    static String applyCase(String typed, String candidate) {
        if (typed.isEmpty() || candidate.isEmpty()) return candidate;
        if (isAllCaps(typed)) return candidate.toUpperCase(Locale.ROOT);
        if (Character.isUpperCase(typed.charAt(0))) {
            return candidate.substring(0, 1).toUpperCase(Locale.ROOT) + candidate.substring(1);
        }
        return candidate;
    }

    /**
     * Consonant skeleton of a Roman Urdu / Punjabi spelling, so that spellings that sound the same
     * meet: v->w, q->k, h after a consonant dropped, doubled letters collapsed, vowels (and y)
     * dropped except a leading one. acha, achha, accha -> "ac"; theek, thik, theak -> "tk".
     */
    static String skeleton(String word) {
        StringBuilder sb = new StringBuilder();
        String w = norm(word);
        char prev = 0;
        for (int i = 0; i < w.length(); i++) {
            char c = w.charAt(i);
            if (!Character.isLetter(c)) continue;
            if (c == 'v') c = 'w';
            if (c == 'q') c = 'k';
            if (c == 'h' && prev != 0 && !isVowel(prev) && prev != 'h') {
                continue;
            }
            boolean vowel = isVowel(c);
            if (vowel && sb.length() > 0) {
                prev = c;
                continue;
            }
            if (sb.length() > 0 && sb.charAt(sb.length() - 1) == c) {
                prev = c;
                continue;
            }
            sb.append(c);
            prev = c;
        }
        return sb.toString();
    }

    // QWERTY neighbours, for cheaper "fat finger" substitutions.
    private static final String[] ROWS = {"qwertyuiop", "asdfghjkl", "zxcvbnm"};

    static boolean adjacent(char a, char b) {
        int ra = -1, ca = -1, rb = -1, cb = -1;
        for (int r = 0; r < ROWS.length; r++) {
            int ia = ROWS[r].indexOf(a);
            if (ia >= 0) {
                ra = r;
                ca = ia;
            }
            int ib = ROWS[r].indexOf(b);
            if (ib >= 0) {
                rb = r;
                cb = ib;
            }
        }
        if (ra < 0 || rb < 0) return false;
        // Rows are staggered by about half a key, so compare positions on a shared scale.
        double xa = ca + ra * 0.5;
        double xb = cb + rb * 0.5;
        return Math.abs(ra - rb) <= 1 && Math.abs(xa - xb) <= 1.0 && a != b;
    }

    private static double subCost(char a, char b) {
        if (a == b) return 0;
        if (isVowel(a) && isVowel(b)) return 0.6;   // kia / kya, theek / theak
        if ((a == 'v' && b == 'w') || (a == 'w' && b == 'v')) return 0.5;
        if ((a == 'q' && b == 'k') || (a == 'k' && b == 'q')) return 0.5;
        if (adjacent(a, b)) return 0.7;
        return 1.0;
    }

    /** Cost of inserting or deleting s[i] (neighbours decide if it is a doubled letter). */
    private static double indelCost(String s, int i) {
        char c = s.charAt(i);
        if ((i > 0 && s.charAt(i - 1) == c) || (i + 1 < s.length() && s.charAt(i + 1) == c)) return 0.4;
        if (isVowel(c)) return 0.7;   // kr / kar, bht / bohat
        if (c == 'h') return 0.6;     // acha / achha, thik / tik
        return 1.0;
    }

    /**
     * Weighted edit distance (insert, delete, substitute, swap two neighbours) tuned for Roman
     * Urdu spelling variation. Returns a value above maxDist as soon as the answer must exceed it.
     */
    static double distance(String a, String b, double maxDist) {
        int n = a.length(), m = b.length();
        double[][] d = new double[n + 1][m + 1];
        d[0][0] = 0;
        for (int i = 1; i <= n; i++) d[i][0] = d[i - 1][0] + indelCost(a, i - 1);
        for (int j = 1; j <= m; j++) d[0][j] = d[0][j - 1] + indelCost(b, j - 1);
        for (int i = 1; i <= n; i++) {
            double rowMin = Double.MAX_VALUE;
            for (int j = 1; j <= m; j++) {
                char ca = a.charAt(i - 1), cb = b.charAt(j - 1);
                double v = Math.min(
                    d[i - 1][j] + indelCost(a, i - 1),
                    Math.min(d[i][j - 1] + indelCost(b, j - 1), d[i - 1][j - 1] + subCost(ca, cb)));
                if (i > 1 && j > 1 && ca == b.charAt(j - 2) && a.charAt(i - 2) == cb && ca != cb) {
                    v = Math.min(v, d[i - 2][j - 2] + 0.6);   // swapped letters: bhia / bhai
                }
                d[i][j] = v;
                if (v < rowMin) rowMin = v;
            }
            if (rowMin > maxDist) return rowMin;
        }
        return d[n][m];
    }
}
