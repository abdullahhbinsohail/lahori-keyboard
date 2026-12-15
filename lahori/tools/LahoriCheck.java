/*
 * Lahori Keyboard - laptop checker for the suggestion engine. Run through check.py.
 * Licensed under the Apache License, Version 2.0.
 */

import org.lahorikeyboard.nlp.LahoriEngine;

import java.io.BufferedReader;
import java.io.FileInputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * Usage:
 *   java LahoriCheck cases &lt;dict.tsv&gt; &lt;regression_cases.csv&gt;   run every case, exit 1 on failure
 *   java LahoriCheck try &lt;dict.tsv&gt; word [word ...]           show what the keyboard would suggest
 */
public final class LahoriCheck {
    private static final int STRIP = 3;   // suggestions visible without scrolling
    private static final int MAX = 8;     // FlorisBoard asks for 8

    public static void main(String[] args) throws Exception {
        if (args.length < 2) {
            System.err.println("usage: LahoriCheck cases <dict.tsv> <cases.csv> | try <dict.tsv> word...");
            System.exit(2);
        }
        LahoriEngine engine;
        try (BufferedReader r = open(args[1])) {
            engine = LahoriEngine.load(r);
        }
        for (String w : engine.loadWarnings()) System.out.println("dictionary warning: " + w);
        if (engine.isSample()) {
            System.out.println("NOTE: dictionary was built from the SAMPLE table, not the real frequency table.");
        }
        if (args[0].equals("try")) {
            for (int i = 2; i < args.length; i++) show(engine, args[i]);
        } else if (args[0].equals("cases")) {
            System.exit(runCases(engine, args[2]) ? 0 : 1);
        } else {
            System.err.println("unknown command " + args[0]);
            System.exit(2);
        }
    }

    private static BufferedReader open(String path) throws Exception {
        return new BufferedReader(new InputStreamReader(new FileInputStream(path), StandardCharsets.UTF_8));
    }

    private static void show(LahoriEngine engine, String typed) {
        List<LahoriEngine.Suggestion> s = engine.suggest(typed, MAX, false);
        LahoriEngine.Entry e = engine.entry(typed);
        System.out.println();
        System.out.println("typed: " + typed + (e != null
            ? "   (in dictionary: " + e.langs + ", seen " + e.count + "x, group " + e.group + ")"
            : "   (not in dictionary)"));
        if (s.isEmpty()) System.out.println("  (no suggestions)");
        for (int i = 0; i < s.size(); i++) {
            System.out.println("  " + (i + 1) + ". " + s.get(i) + (i < STRIP ? "" : "   (scroll)"));
        }
        List<String> spell = engine.spell(typed, 3);
        System.out.println("  spell check: " + (spell == null ? "ok" : "underlined, offers " + spell));
    }

    private static boolean runCases(LahoriEngine engine, String casesPath) throws Exception {
        int pass = 0, fail = 0;
        List<String> failures = new ArrayList<String>();
        try (BufferedReader r = open(casesPath)) {
            String header = r.readLine();
            if (header == null) {
                System.out.println("no cases");
                return true;
            }
            String line;
            int lineNo = 1;
            while ((line = r.readLine()) != null) {
                lineNo++;
                if (line.trim().isEmpty() || line.startsWith("#")) continue;
                List<String> f = splitCsv(line);
                while (f.size() < 6) f.add("");
                String id = f.get(0), fix = f.get(1), typed = f.get(2), expect = f.get(3).toLowerCase(Locale.ROOT),
                    value = f.get(4), note = f.get(5);
                String problem = check(engine, typed, expect, value);
                String label = id + " [" + fix + "] '" + typed + "' " + expect + (value.isEmpty() ? "" : " '" + value + "'");
                if (problem == null) {
                    pass++;
                    System.out.println("PASS " + label);
                } else {
                    fail++;
                    String msg = "FAIL " + label + " -> " + problem + (note.isEmpty() ? "" : "   (" + note + ")");
                    System.out.println(msg);
                    failures.add(msg);
                }
            }
        }
        System.out.println();
        System.out.println(pass + " passed, " + fail + " failed");
        for (String f : failures) System.out.println("  " + f);
        return fail == 0;
    }

    /** Returns null if the case holds, otherwise what went wrong. */
    static String check(LahoriEngine engine, String typed, String expect, String value) {
        List<LahoriEngine.Suggestion> s = engine.suggest(typed, MAX, false);
        LahoriEngine.Suggestion auto = null;
        for (LahoriEngine.Suggestion x : s) if (x.autoCommit) auto = x;
        List<String> top = new ArrayList<String>();
        for (int i = 0; i < s.size() && i < STRIP; i++) top.add(s.get(i).text);
        List<String> all = new ArrayList<String>();
        for (LahoriEngine.Suggestion x : s) all.add(x.text);
        String got = "got " + all + (auto == null ? "" : ", bold: " + auto.text);
        if (expect.equals("known")) {
            return engine.isKnown(typed) ? null : "not in dictionary";
        } else if (expect.equals("unknown")) {
            return engine.isKnown(typed) ? "is in dictionary" : null;
        } else if (expect.equals("no_autocorrect")) {
            return auto == null ? null : "marked bold: " + auto.text;
        } else if (expect.equals("autocorrects_to")) {
            return auto != null && auto.text.equalsIgnoreCase(value) ? null : got;
        } else if (expect.equals("not_autocorrect_to")) {
            return auto != null && auto.text.equalsIgnoreCase(value) ? "marked bold: " + auto.text : null;
        } else if (expect.equals("first")) {
            return !s.isEmpty() && s.get(0).text.equals(value) ? null : got;
        } else if (expect.equals("suggests")) {
            for (String t : top) if (t.equalsIgnoreCase(value)) return null;
            return "not in first " + STRIP + ": " + got;
        } else if (expect.equals("not_suggests")) {
            for (String t : all) if (t.equalsIgnoreCase(value)) return "still suggested: " + got;
            return null;
        }
        return "unknown expect '" + expect + "' (use known, unknown, no_autocorrect, autocorrects_to, "
            + "not_autocorrect_to, first, suggests, not_suggests)";
    }

    /** Minimal CSV split that understands "quoted, fields". */
    static List<String> splitCsv(String line) {
        List<String> out = new ArrayList<String>();
        StringBuilder cur = new StringBuilder();
        boolean q = false;
        for (int i = 0; i < line.length(); i++) {
            char c = line.charAt(i);
            if (q) {
                if (c == '"' && i + 1 < line.length() && line.charAt(i + 1) == '"') {
                    cur.append('"');
                    i++;
                } else if (c == '"') {
                    q = false;
                } else {
                    cur.append(c);
                }
            } else if (c == '"') {
                q = true;
            } else if (c == ',') {
                out.add(cur.toString().trim());
                cur.setLength(0);
            } else {
                cur.append(c);
            }
        }
        out.add(cur.toString().trim());
        return out;
    }
}
