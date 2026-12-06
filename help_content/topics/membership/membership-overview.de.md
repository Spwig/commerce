---
title: Mitgliedschaftsübersicht
---

Mitgliedschaften ermöglichen es Ihnen, einen Mitgliederclub über Ihrem Shop zu betreiben. Erstellen Sie eine oder mehrere **Stufen** — wie eine kostenlose "Friends & Family"-Stufe oder eine kostenpflichtige "VIP"-Stufe — und gewähren Sie den Kunden in jeder Stufe niedrigere Preise, exklusiven Zugriff auf bestimmte Produkte oder beides. Im Gegensatz zum Treueprogramm (in das Kunden durch Ausgaben einsteigen), wird eine Mitgliedschaft **erteilt**: von Ihnen, durch eine Selbstregistrierung oder durch das Abo eines kostenpflichtigen Plans.

![Mitgliedschafts-Dashboard](/static/core/admin/img/help/membership-overview/membership-dashboard.webp)

## Wo Sie die Mitgliedschaft finden

Die Mitgliedschaft hat eine eigene Gruppe in der Admin-Seitenleiste, mit sechs Bereichen darunter:

| Seitenleisten-Eintrag | Wofür es ist |
|---|---|
| **Mitgliedschaft** (die Gruppe selbst) | Öffnet das Dashboard — eine Übersicht Ihres Mitgliedschaftsprogramms auf einen Blick |
| **Mitglieder** | Die Liste aller Kunden, die jemals eine Mitgliedschaft hatten, und deren aktueller Status |
| **Stufen** | Erstellen und Konfigurieren der Stufen, denen Kunden angehören können |
| **Mitgliederpreise** | Explizite Produktpreise für Stufen, die eine Preisliste anstelle eines Prozentsatzrabatts verwenden |
| **Produktzugänge** | Produktbezogene Regeln dafür, was Nicht-Mitglieder sehen oder kaufen können |
| **Einladungen** | Laden Sie Personen per E-Mail in eine Stufe ein und sehen Sie Einladungen, die Ihre Mitglieder gesendet haben |
| **Anfragen** | Die Genehmigungs-Warteschlange für Kunden, die sich um eine Stufe beworben haben, die eine Genehmigung erfordert |

Klicken Sie in der Seitenleiste auf **Mitgliedschaft**, um zum oben gezeigten Dashboard zu gelangen. Die vier Statistik-Karten zeigen Ihre Gesamtzahl der Mitglieder, wie viele derzeit **Aktiv** sind, wie viele **Ausstehend** sind und wie viele Stufen Sie aktiviert haben. Darunter listet der Bereich **Stufen** jede Stufe mit ihrem Preismodus und der Mitgliederzahl auf, und **Neueste Mitglieder** zeigt die letzten Erteilungen mit ihrem Status. Die Schaltflächen **Neue Stufe** und **Alle Mitglieder** oben sind Shortcuts zu den beiden Admin-Listen, die Sie am häufigsten verwenden werden.

## Wie eine Stufe ausgewählt wird

Ein Kunde kann nur einer Mitgliedschaft gleichzeitig angehören, aber Ihre Stufen selbst sind unabhängig — Sie könnten eine kostenlose Stufe und mehrere kostenpflichtige haben. Jede Stufe hat einen **Rang**: Wenn Sie jemals ein Szenario entwerfen, in dem ein Kunde für mehr als eine Stufe qualifiziert sein könnte, ist die Stufe mit dem höheren Rang diejenige, die Spwig als maßgeblich behandelt. In der Praxis, da ein Kunde nur einen einzelnen Mitgliedschaftseintrag hält, ist der Rang vor allem für Ihre eigene Planung relevant — geben Sie Ihrer besten, exklusivsten Stufe die höchste Rangnummer.

Die Auswirkung einer Mitgliedschaft auf Preise und Sichtbarkeit basiert nie auf einem gespeicherten "ist Mitglied"-Flag — Spwig prüft immer den Live-Eintrag (seinen Status und Ablaufdatum, sowie das verknüpfte Abo für kostenpflichtige Stufen) in dem Moment, in dem ein Preis angezeigt oder ein Kauf versucht wird. Das bedeutet, dass ein abgelaufenes Abo oder eine stornierte Mitgliedschaft die Freischaltung von Mitgliederpreisen sofort stoppt, ohne dass etwas übrig bleibt, das aufgeräumt werden muss.

## Die vier Dinge, die ein Mitgliedschaftsprogramm steuert

1. **Preise** — Mitglieder können weniger als den öffentlichen Preis zahlen. Siehe [Einrichten von Mitgliedschaftsstufen](membership-tiers), um zu erfahren, wie Sie dies pro Stufe konfigurieren, und [Nur für Mitglieder Preise](member-pricing), um zu erfahren, wie der Rabatt tatsächlich berechnet und berechnet wird.
2. **Sichtbarkeit und Kaufzugang** — Sie können einen Preis ausblenden, einen Kauf blockieren oder ein Produkt vollständig vor Nicht-Mitgliedern verbergen. Siehe [Nur für Mitglieder Zugänge](membership-gates).
3. **Wer ein Mitglied wird** — Sie erteilen es von der Kundenliste aus, der Kunde tritt selbst bei, Sie oder Ihre Mitglieder senden eine Einladung, oder der Kunde bittet um Beitritt und Sie genehmigen dies. Siehe [Kunden in Mitglieder umwandeln](managing-members), [Personen zu einer Mitgliedschaftsstufe einladen](membership-invitations) und [Mitgliedschaftsanfragen genehmigen](membership-requests).
4. **Kostenpflichtige Mitgliedschaft per Abo** — eine Stufe kann als wiederkehrender Abo-Plan verkauft werden, wobei die Mitgliedschaft automatisch erteilt und widerrufen wird, wenn sich der Status des Abos ändert.

## Tipps

- Beginnen Sie mit einem kostenlosen Tarif, bevor Sie kostenpflichtige Tarife einrichten – das ist der schnellste Weg, um sicherzustellen, dass Ihre Preisgestaltung und Zugangskontrollen aus Kundensicht korrekt sind, bevor Geld fließt.
- Sie möchten einen selektiven Club?

Aktivieren Sie bei einem Tarif die Option **Zutritt nur nach Genehmigung** und prüfen Sie die Anträge unter **Mitgliedschaft > Anfragen**, oder laden Sie Personen direkt unter **Mitgliedschaft > Einladungen** ein.
- Das Deaktivieren eines Tarifs (Abwählen von **Aktiviert**) ist umkehrbar und stoppt sofort die Vergabe des Rabatts oder der Zugangsberechtigungen – nutzen Sie dies, um einen Tarif zu pausieren, ohne dessen Verlauf zu löschen.
- Wenn Sie zusätzlich das Treuepunkteprogramm betreiben, ist das optionale Feld **Verknüpfter Treuetarif** bei einem Mitgliedschaftstarif lediglich ein Querverweis für Ihre eigenen Aufzeichnungen; er synchronisiert Punkte oder Status nicht automatisch.
- Gewähren Sie bestimmten Mitarbeitenden den Zugriff auf diesen gesamten Bereich über **Mitarbeiterrollen**, unter der Berechtigungskategorie **Mitgliedschaft**, ohne sie zu vollständigen Administratoren zu machen.