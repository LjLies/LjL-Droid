// SPDX-FileCopyrightText: 2026 LjL
// SPDX-License-Identifier: GPL-3.0-or-later

// The reference for "Sharing logs" in ../app-guidelines.md: the two screens as in screens.png,
// which is drawn by this code. Copy it into an app and keep the parts the app needs; its texts
// become string resources, and its theme the app's own.

package io.github.ljlies.reference

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Share
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Checkbox
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilledTonalButton
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.ListItem
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Slider
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.role
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.toggleableState
import androidx.compose.ui.state.ToggleableState
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.unit.dp
import kotlin.math.roundToInt

/** [status]: whatever else the app shows here, above the log. [log]: newest first. */
@Composable
fun DiagnosticsScreen(status: String, log: List<String>, onBack: () -> Unit, onShare: () -> Unit, onClear: () -> Unit) {
    var clearing by remember { mutableStateOf(false) }
    if (clearing) AlertDialog(
        onDismissRequest = { clearing = false },
        title = { Text("Clear the log?") },
        text = { Text("It can’t be brought back.") },
        confirmButton = { TextButton(onClick = { clearing = false; onClear() }) { Text("Clear") } },
        dismissButton = { TextButton(onClick = { clearing = false }) { Text("Cancel") } },
    )
    Scaffold(topBar = {
        BackBar("Diagnostics", onBack) {
            IconButton(onClick = onShare, enabled = status.isNotEmpty() || log.isNotEmpty()) { Icon(Icons.Filled.Share, "Share") }
        }
    }) { padding ->
        Column(Modifier.padding(padding).fillMaxSize().verticalScroll(rememberScrollState()).padding(16.dp)) {
            Text(status, style = MaterialTheme.typography.bodyMedium)
            Row(Modifier.fillMaxWidth().padding(top = 16.dp), verticalAlignment = Alignment.CenterVertically) {
                Heading("Log", Modifier.weight(1f))
                TextButton(onClick = { clearing = true }, enabled = log.isNotEmpty()) { Text("Clear") }
            }
            if (log.isEmpty()) Text("Nothing yet", style = MaterialTheme.typography.bodyMedium)
            else Text(log.joinToString("\n"), style = MaterialTheme.typography.bodySmall, fontFamily = FontFamily.Monospace)
        }
    }
}

/** A kind of private data. [adds]: what turning it on adds, the same whether it's [on] or off. */
data class Private(val title: String, val adds: String, val on: Boolean)

data class Group(val name: String, val included: Boolean)

data class Entry(val title: String, val time: String, val included: Boolean)

/**
 * [about]: what the file holds and what it tells about the user. An empty list, or a [total] of 0,
 * leaves its part out. [onText] is null for data that is shared only as a file.
 */
@Composable
fun ShareScreen(
    title: String, about: String, private: List<Private>, last: Int, total: Int, groups: List<Group>, entries: List<Entry>,
    count: String?, canShare: Boolean, onBack: () -> Unit,
    onPrivate: (Private) -> Unit, onLast: (Int) -> Unit, onGroup: (Group) -> Unit, onEntry: (Entry) -> Unit,
    onFile: () -> Unit, onText: (() -> Unit)?,
) {
    Scaffold(
        topBar = { BackBar(title, onBack) },
        bottomBar = {
            Surface {
                Column(
                    Modifier.navigationBarsPadding().fillMaxWidth().padding(16.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    count?.let { Text(it, style = MaterialTheme.typography.titleSmall) }
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Button(onClick = onFile, enabled = canShare, modifier = Modifier.weight(1f)) { Text("As file") }
                        onText?.let { FilledTonalButton(onClick = it, enabled = canShare, modifier = Modifier.weight(1f)) { Text("As text") } }
                    }
                }
            }
        },
    ) { padding ->
        // List items have side margins of their own: the rest is given the same ones
        Column(Modifier.padding(padding).fillMaxSize().verticalScroll(rememberScrollState())) {
            val margin = Modifier.padding(horizontal = 16.dp)
            Text(
                about, margin.padding(vertical = 8.dp),
                style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            for (p in private) ListItem(
                onClick = { onPrivate(p) },
                modifier = Modifier.semantics { role = Role.Switch; toggleableState = ToggleableState(p.on) },
                supportingContent = { Text(p.adds) },
                trailingContent = { Switch(checked = p.on, onCheckedChange = null) },
            ) { Text(p.title) }
            if (total > 0) {
                Text(
                    if (last < total) "The last $last of $total steps" else "All $total steps",
                    margin.padding(top = 8.dp), style = MaterialTheme.typography.bodyLarge,
                )
                Slider(value = last.toFloat(), onValueChange = { onLast(it.roundToInt()) }, valueRange = 1f..total.toFloat(), modifier = margin)
            }
            if (groups.isNotEmpty()) {
                Heading("Categories", margin.padding(top = 16.dp, bottom = 4.dp))
                FlowRow(margin, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    for (g in groups) FilterChip(selected = g.included, onClick = { onGroup(g) }, label = { Text(g.name) })
                }
            }
            if (entries.isNotEmpty()) Heading("Notes", margin.padding(top = 16.dp, bottom = 4.dp))
            for (e in entries) ListItem(
                onClick = { onEntry(e) },
                modifier = Modifier.semantics { role = Role.Checkbox; toggleableState = ToggleableState(e.included) },
                supportingContent = { Text(e.time) },
                leadingContent = { Checkbox(checked = e.included, onCheckedChange = null) },
            ) { Text(e.title) }
        }
    }
}

@Composable
private fun Heading(text: String, modifier: Modifier) =
    Text(text, modifier.semantics { heading() }, style = MaterialTheme.typography.titleSmall, color = MaterialTheme.colorScheme.primary)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun BackBar(title: String, onBack: () -> Unit, actions: @Composable () -> Unit = {}) = TopAppBar(
    title = { Text(title) },
    navigationIcon = { IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, "Back") } },
    actions = { actions() },
)
