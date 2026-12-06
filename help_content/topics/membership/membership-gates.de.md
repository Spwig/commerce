---
title: 'Nur für Mitglieder: Zugangskontrollen'
---

Eine Zugangskontrolle steuert, was ein Nichtmitglied auf einem bestimmten Produkt sehen oder tun kann, unabhängig von der Preisgestaltung. Verwenden Sie eine Zugangskontrolle, wenn Sie ein Produkt ausschließlich für Mitglieder reservieren möchten – sei es, um den Preis zu verbergen, die Kaufschaltfläche zu blockieren oder das Produkt vollständig zu verstecken.

## Die drei Modusarten der Zugangskontrolle

Navigieren Sie zu **Mitgliedschaft > Produktzugänge**, suchen Sie das Produkt, das Sie einschränken möchten (oder fügen Sie es hinzu), und wählen Sie einen **Nur für Mitglieder-Modus**:

| Modus | Was ein Nichtmitglied sieht |
|---|---|
| **Für alle offen** | Keine Einschränkung – der Standard für jedes Produkt |
| **Preis für Nichtmitglieder verbergen** | Die Produktseite und die Listen zeigen das Produkt an, aber der Preis wird erst angezeigt, wenn der Kunde ein qualifiziertes Mitglied ist |
| **Preis anzeigen, Kauf durch Nichtmitglieder blockieren** | Der Preis ist sichtbar, aber das Hinzufügen zum Warenkorb und der Checkout werden für Nichtmitglieder blockiert |
| **Produkt vollständig für Nichtmitglieder verbergen** | Das Produkt erscheint nirgendwo, wo ein Nichtmitglied es sehen würde – weder in Listen, in der Suche noch über einen direkten Link |

Optional können Sie eine **Erforderliche Stufe** festlegen – lassen Sie das Feld leer, damit *jedes* aktive Mitglied die Zugangskontrolle passieren kann, oder wählen Sie eine bestimmte Stufe (z. B. nur VIP), damit andere Mitglieder für dieses eine Produkt wie Nichtmitglieder behandelt werden.

## Moduswahl: Der SEO-Abwägung

**Preis verbergen** und **Preis anzeigen, Kauf blockieren** halten das Produkt auffindbar – es wird von Suchmaschinen indexiert, erscheint in Ihrer Sitemap und in Ihren Produkt-Feeds und kann organischen Traffic und „Teaser“-Interesse wecken, auch von Personen, die noch keine Mitglieder sind. Dies ist in der Regel die bessere Wahl, wenn Sie die Exklusivität selbst als Teil Ihres Marketings nutzen möchten.

**Produkt vollständig verbergen** entfernt das Produkt aus den Shop-Listen, der Suche und (da es für anonyme Besucher nicht gerendert wird) effektiv auch aus der Indexierung durch Suchmaschinen. Wählen Sie dies nur, wenn ein Produkt wirklich nicht von der Öffentlichkeit auffindbar sein sollte – beispielsweise ein internes Handelskatalog oder eine Produktlinie unter Embargo bis zum Launch.

Wenn Sie unsicher sind, beginnen Sie mit **Preis verbergen** oder **Preis anzeigen, Kauf blockieren** – Sie können die Einstellung später jederzeit auf **Vollständig verbergen** verschärfen, aber die Wiederherstellung der verlorenen Sichtbarkeit in Suchmaschinen nach dem Verbergen eines Produkts dauert länger.

## Shopweiter Standard

Standardmäßig ist jedes Produkt **Für alle offen**. Um den *gesamten Shop* an einer Stelle nur für Mitglieder zu machen, setzen Sie den **Shopweiten Nur-für-Mitglieder-Modus** unter **Site-Einstellungen > E-Commerce** (optional in Kombination mit einer **Shopweiten erforderlichen Stufe**). Jedes Produkt erbt dann diese Zugangskontrolle – mit Ausnahme von Produkten, die über eine eigene Zugangskontrolle verfügen, die den shopweiten Standard immer überschreibt (einschließlich der Einstellung eines einzelnen Produkts zurück auf **Für alle offen**).

## Wie die Qualifikation funktioniert

Ein Besucher „qualifiziert“ sich für eine Zugangskontrolle, wenn er eine aktive Mitgliedschaft besitzt (siehe [Mitgliedschaftsübersicht](membership-overview) für Informationen, was als aktiv gilt) und, wenn die Zugangskontrolle eine **Erforderliche Stufe** angibt, seine Mitgliedschaft genau in dieser Stufe liegt. Ein qualifizierter Besucher sieht das Produkt genau wie ein Produkt ohne Zugangskontrolle – voller Preis, vollständig kaufbar, vollständig sichtbar.

## Beispiel: Ein Early-Access-Drop

**Szenario:** Eine neue Produktlinie sollte in den ersten zwei Wochen nur für Ihre VIP-Stufe sichtbar und kaufbar sein.

1. Veröffentlichen Sie das Produkt wie gewohnt.
2. Gehen Sie zu **Mitgliedschaft > Produktzugänge**, wählen Sie das Produkt aus und setzen Sie den **Nur-für-Mitglieder-Modus** auf **Produkt vollständig für Nichtmitglieder verbergen**.
3. Setzen Sie die **Erforderliche Stufe** auf `VIP`.
4. Nach Ablauf des Early-Access-Zeitraums ändern Sie den Modus zurück auf **Für alle offen**, um es shopweit verfügbar zu machen.

## Tipps

- Ein Gate ist unabhängig von [Nur-Mitglieder-Preisen](member-pricing) — Sie können die Sichtbarkeit eines Produkts einschränken, ohne einen Mitglieder-Rabatt zu gewähren, und umgekehrt.
- Wenn ein Produkt vollständig sichtbar bleiben soll, aber Mitglieder lediglich mit einem niedrigeren Preis belohnt werden sollen, benötigen Sie überhaupt kein Gate — Nur-Mitglieder-Preise übernehmen das eigenständig.
- Kombinieren Sie **Erforderliche Stufe** mit Ihrer höchsten Stufe, um eine echte „VIP-exklusive“ Produktlinie zu erstellen, die sich von niedrigeren Stufen unterscheidet, die nur einen Rabatt erhalten.
- Prüfen Sie eingeblendete Produkte regelmäßig — ein Produkt, das nach Ablauf eines Aktionszeitraums weiterhin auf **Vollständig ausblenden** eingestellt ist, ist für Kunden unsichtbar, die Sie möglicherweise jetzt darauf aufmerksam machen möchten.
- Gates gelten pro Produkt, nicht pro Kategorie — um eine gesamte Kategorie einzublenden, wenden Sie denselben Modus auf jedes Produkt darin an.