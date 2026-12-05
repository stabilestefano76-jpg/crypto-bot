import { useCallback, useEffect, useState } from "react";
import { Pressable, ScrollView, StyleSheet, Switch, Text, TextInput, View } from "react-native";
import { useRouter } from "expo-router";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { Ionicons } from "@expo/vector-icons";
import { testsApi, TestRow, TestStrategy } from "@/src/api";
import { colors, font, radius, spacing } from "@/src/theme";

const usd = (n?: number | null) => (n === undefined || n === null || isNaN(n) ? "-" : `${n < 0 ? "-" : n > 0 ? "+" : ""}$${Math.abs(n).toFixed(2)}`);
const px = (n?: number | null) => {
  if (n === undefined || n === null || isNaN(n)) return "-";
  const d = n >= 100 ? 2 : n >= 1 ? 4 : n >= 0.01 ? 5 : 7;
  return n.toFixed(d);
};
const orario = (v?: string | null) => {
  if (!v) return "-";
  const dt = new Date(v);
  return isNaN(dt.getTime()) ? "-" : dt.toLocaleString("it-IT", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
};
const num = (s: string) => parseFloat(String(s).replace(",", "."));

export default function TestsScreen() {
  const insets = useSafeAreaInsets();
  const router = useRouter();
  const [list, setList] = useState<TestStrategy[]>([]);
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const [f, setF] = useState<Record<string, string>>({});

  const load = useCallback(async () => {
    try {
      const r = await testsApi.status();
      setList(r.strategies);
      setF((c) => {
        if (Object.keys(c).length || !r.strategies[0]) return c;
        const g = r.strategies[0].config;
        return { capital: String(g.capital), risk_pct: String(g.risk_pct), max_open: String(g.max_open), target_r: String(g.target_r), min_r: String(g.min_r) };
      });
    } catch (e: any) {
      setMsg(String(e?.message ?? "Errore"));
    }
  }, []);
  useEffect(() => {
    load();
    const t = setInterval(load, 15000);
    return () => clearInterval(t);
  }, [load]);

  const act = async (fn: () => Promise<unknown>, ok = "") => {
    setBusy(true);
    try { await fn(); setMsg(ok); } catch (e: any) { setMsg("ERRORE: " + String(e?.message ?? e)); }
    setBusy(false); load();
  };

  const posRow = (p: TestRow, open: boolean) => (
    <View key={p.id} style={styles.pos}>
      <View style={styles.row}>
        <Text style={styles.big}>{p.symbol.replace("USDC", "")} · {p.side === "long" ? "LONG" : "SHORT"}</Text>
        <Text style={[styles.big, { color: ((open ? p.floating_pnl : p.pnl) ?? 0) >= 0 ? colors.success : colors.error }]}>{usd(open ? p.floating_pnl : p.pnl)}</Text>
      </View>
      <Text style={styles.line}>Entrata {px(p.entry)} · stop {px(p.stop)} · obiettivo {px(p.target)} ({p.rr} volte il rischio)</Text>
      <Text style={styles.line}>POC {px(p.poc)} · importo {p.notional.toFixed(2)} · perdita max {p.max_loss.toFixed(2)}</Text>
      {open
        ? <Text style={styles.line}>Prezzo ora {px(p.current_price)} · aperta {orario(p.opened_at)}</Text>
        : <Text style={styles.line}>Uscita {px(p.exit)} ({p.reason}) · {orario(p.opened_at)} → {orario(p.closed_at)}</Text>}
      {open && (
        <Pressable style={[styles.btn, styles.btnGhost]} disabled={busy} onPress={() => act(() => testsApi.close(p.id), "Posizione chiusa.")}>
          <Text style={styles.btnText}>Chiudi ora</Text>
        </Pressable>
      )}
    </View>
  );

  return (
    <View style={[styles.root, { paddingTop: insets.top }]}>
      <View style={styles.header}>
        <Pressable onPress={() => router.back()} hitSlop={12}><Ionicons name="chevron-back" size={26} color={colors.onSurface} /></Pressable>
        <Text style={styles.title}>Strategie in test</Text>
        <View style={{ width: 26 }} />
      </View>
      <ScrollView contentContainerStyle={{ padding: spacing.lg, paddingBottom: 60 }}>
        <View style={styles.card}>
          <Text style={styles.note}>Qui provi strategie nuove, ognuna con il suo capitale finto e le sue operazioni separate. Nessun ordine va a Bybit e non toccano le altre pagine. Se dopo un po' di operazioni il risultato è buono, la strategia può passare al bot vero.</Text>
        </View>
        {!!msg && <Text style={[styles.msg, { color: msg.startsWith("ERRORE") ? colors.error : colors.success }]}>{msg}</Text>}
        {list.map((s) => (
          <View key={s.id}>
            <View style={styles.card}>
              <Text style={styles.big}>{s.name}</Text>
              <Text style={styles.note}>{s.desc}</Text>
              <View style={[styles.row, { marginTop: spacing.md }]}>
                <Text style={styles.line}>Strategia accesa</Text>
                <Switch value={s.config.enabled} disabled={busy} onValueChange={(v) => act(() => testsApi.setConfig({ id: s.id, enabled: v }), v ? "Accesa: controlla il mercato ogni 5 minuti." : "Spenta.")} />
              </View>
              <Text style={styles.line}>Capitale finto {s.config.capital} → ora {s.stats.equity.toFixed(2)} · risultato {usd(s.stats.total)}</Text>
              <Text style={styles.line}>Chiuse {s.stats.trades} (vinte {s.stats.wins}){s.stats.profit_factor !== null ? ` · guadagni/perdite ${s.stats.profit_factor}` : ""}</Text>
              {s.stats.trades < 30 && <Text style={styles.note}>Servono almeno 30 operazioni chiuse prima di giudicare: con meno è fortuna o sfortuna.</Text>}
            </View>

            <View style={styles.card}>
              <Text style={styles.big}>Impostazioni</Text>
              {([["capital", "Capitale finto (USDC)"], ["risk_pct", "Rischio per operazione (% del capitale, da 0,1 a 6)"], ["max_open", "Posizioni aperte insieme (da 1 a 6)"], ["target_r", "Obiettivo (volte il rischio, da 1 a 5)"], ["min_r", "Minimo accettato (volte il rischio, da 0,5 a 3)"]] as [string, string][]).map(([k, label]) => (
                <View key={k}>
                  <Text style={styles.note}>{label}</Text>
                  <TextInput style={styles.inp} value={f[k] ?? ""} onChangeText={(v) => setF((c) => ({ ...c, [k]: v }))} keyboardType="decimal-pad" />
                </View>
              ))}
              <Pressable style={[styles.btn, { opacity: busy ? 0.4 : 1 }]} disabled={busy} onPress={() => {
                const b: Record<string, unknown> = { id: s.id };
                for (const k of Object.keys(f)) b[k] = num(f[k]);
                act(() => testsApi.setConfig(b), "✓ Salvato.");
              }}>
                <Text style={styles.btnText}>Salva impostazioni</Text>
              </Pressable>
            </View>

            <View style={styles.card}>
              <Text style={styles.big}>Posizioni aperte ({s.open.length})</Text>
              {s.open.length === 0 && <Text style={styles.note}>Nessuna posizione aperta.</Text>}
              {s.open.map((p) => posRow(p, true))}
            </View>

            <View style={styles.card}>
              <Text style={styles.big}>Cosa sta guardando il bot</Text>
              <Text style={styles.note}>{s.config.enabled ? `Aggiornato: ${orario(s.watch_at)}` : "Strategia spenta: accendila per vedere lo stato delle monete."}</Text>
              {s.watch.map((w) => <Text key={w.symbol} style={styles.line}>{w.symbol.replace("USDC", "")}: {w.state}</Text>)}
            </View>

            <View style={styles.card}>
              <Text style={styles.big}>Ultime chiuse</Text>
              {s.closed.length === 0 && <Text style={styles.note}>Ancora nessuna.</Text>}
              {s.closed.map((p) => posRow(p, false))}
            </View>

            <View style={styles.card}>
              <Text style={styles.big}>Diario</Text>
              {s.events.length === 0 && <Text style={styles.note}>Vuoto.</Text>}
              {s.events.map((e, i) => <Text key={i} style={styles.note}>{orario(e.at)} · {e.symbol.replace("USDC", "")} · {e.text}</Text>)}
              <Pressable style={[styles.btn, styles.btnGhost]} disabled={busy} onPress={() => act(() => testsApi.reset(s.id), "Test azzerato: si riparte da capitale finto pulito.")}>
                <Text style={styles.btnText}>Azzera questo test (cancella operazioni e diario)</Text>
              </Pressable>
            </View>
          </View>
        ))}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", paddingHorizontal: spacing.lg, paddingVertical: spacing.md },
  title: { color: colors.onSurface, fontSize: font.lg, fontWeight: "700" },
  card: { backgroundColor: colors.surfaceSecondary, borderRadius: radius.lg, padding: spacing.lg, marginBottom: spacing.md, borderWidth: 1, borderColor: colors.border },
  pos: { borderTopWidth: 1, borderTopColor: colors.border, paddingTop: spacing.sm, marginTop: spacing.sm },
  big: { color: colors.onSurface, fontSize: font.base, fontWeight: "700", marginBottom: spacing.xs },
  line: { color: colors.onSurfaceSecondary, fontSize: font.base, marginTop: spacing.xs },
  note: { color: colors.onSurfaceTertiary, fontSize: font.sm, marginTop: spacing.sm },
  row: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", marginBottom: spacing.xs },
  btn: { backgroundColor: colors.brand, borderRadius: radius.lg, padding: spacing.lg, alignItems: "center", marginTop: spacing.md },
  btnGhost: { backgroundColor: colors.surfaceTertiary },
  btnText: { color: colors.onBrand, fontWeight: "700", fontSize: font.base },
  msg: { fontSize: font.base, marginBottom: spacing.md },
  inp: { backgroundColor: colors.surfaceTertiary, color: colors.onSurface, borderRadius: radius.md, padding: spacing.sm, marginTop: spacing.xs, fontSize: font.base },
});
