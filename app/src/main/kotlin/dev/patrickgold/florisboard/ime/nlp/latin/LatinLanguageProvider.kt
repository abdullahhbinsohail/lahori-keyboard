/*
 * Copyright (C) 2022-2025 The FlorisBoard Contributors
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 *
 * MODIFIED for Lahori Keyboard (2026): the placeholder suggestion and spelling logic was replaced
 * with org.lahorikeyboard.nlp.LahoriEngine, which reads ime/dict/lahori.tsv (built from
 * lahori/data/frequency_table.csv). Debug logging of suggestions was removed so nothing typed is logged.
 */

package dev.patrickgold.florisboard.ime.nlp.latin

import android.content.Context
import dev.patrickgold.florisboard.appContext
import dev.patrickgold.florisboard.ime.core.Subtype
import dev.patrickgold.florisboard.ime.editor.EditorContent
import dev.patrickgold.florisboard.ime.nlp.SpellingProvider
import dev.patrickgold.florisboard.ime.nlp.SpellingResult
import dev.patrickgold.florisboard.ime.nlp.SuggestionCandidate
import dev.patrickgold.florisboard.ime.nlp.SuggestionProvider
import dev.patrickgold.florisboard.ime.nlp.WordSuggestionCandidate
import dev.patrickgold.florisboard.lib.devtools.flogError
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.lahorikeyboard.nlp.LahoriEngine

class LatinLanguageProvider(context: Context) : SpellingProvider, SuggestionProvider {
    companion object {
        // Kept unchanged so every existing subtype (keyboard layout) uses this provider.
        const val ProviderId = "org.florisboard.nlp.providers.latin"

        // Built by lahori/tools/build_dictionary.py from lahori/data/frequency_table.csv.
        const val DictionaryAsset = "ime/dict/lahori.tsv"
    }

    private val appContext by context.appContext()

    // One mixed Roman Urdu / English / Punjabi dictionary for every subtype: the keyboard never
    // switches language or forces one language's spelling.
    @Volatile
    private var engine: LahoriEngine? = null

    override val providerId = ProviderId

    override suspend fun create() {
        // Nothing to set up before preload.
    }

    override suspend fun preload(subtype: Subtype) = withContext(Dispatchers.IO) {
        if (engine != null) return@withContext
        try {
            engine = appContext.assets.open(DictionaryAsset).bufferedReader(Charsets.UTF_8).use { reader ->
                LahoriEngine.load(reader)
            }
        } catch (e: Exception) {
            // Logs only the error, never user input.
            flogError { "Could not load $DictionaryAsset: ${e.message}" }
        }
    }

    override suspend fun spell(
        subtype: Subtype,
        word: String,
        precedingWords: List<String>,
        followingWords: List<String>,
        maxSuggestionCount: Int,
        allowPossiblyOffensive: Boolean,
        isPrivateSession: Boolean,
    ): SpellingResult {
        val engine = engine ?: return SpellingResult.unspecified()
        val fixes = engine.spell(word, maxSuggestionCount) ?: return SpellingResult.validWord()
        return SpellingResult.typo(fixes.toTypedArray())
    }

    override suspend fun suggest(
        subtype: Subtype,
        content: EditorContent,
        maxCandidateCount: Int,
        allowPossiblyOffensive: Boolean,
        isPrivateSession: Boolean,
    ): List<SuggestionCandidate> {
        // isPrivateSession needs no special handling: this provider never learns from or stores input.
        val engine = engine ?: return emptyList()
        // Only the composing word: a tapped suggestion replaces exactly this region.
        val word = content.composingText
        if (word.isBlank()) return emptyList()
        return engine.suggest(word, maxCandidateCount, allowPossiblyOffensive).map { s ->
            WordSuggestionCandidate(
                text = s.text,
                secondaryText = null,
                confidence = s.confidence,
                // Bold, and applied when space or punctuation is typed.
                isEligibleForAutoCommit = s.autoCommit,
                isEligibleForUserRemoval = s.kind != "typed",
                sourceProvider = this@LatinLanguageProvider,
            )
        }
    }

    override suspend fun notifySuggestionAccepted(subtype: Subtype, candidate: SuggestionCandidate) {
        // Intentionally empty: accepted words are not recorded.
    }

    override suspend fun notifySuggestionReverted(subtype: Subtype, candidate: SuggestionCandidate) {
        // Backspace right after an automatic fix: stop applying that word automatically until the
        // keyboard restarts. Kept in memory only.
        engine?.noAutoCommitForSession(candidate.text.toString())
    }

    override suspend fun removeSuggestion(subtype: Subtype, candidate: SuggestionCandidate): Boolean {
        // Hidden until the keyboard restarts; kept in memory only.
        val engine = engine ?: return false
        engine.removeForSession(candidate.text.toString())
        return true
    }

    override suspend fun getListOfWords(subtype: Subtype): List<String> {
        return engine?.words() ?: emptyList()
    }

    override suspend fun getFrequencyForWord(subtype: Subtype, word: String): Double {
        return engine?.frequency(word) ?: 0.0
    }

    override suspend fun destroy() {
        engine = null
    }
}
