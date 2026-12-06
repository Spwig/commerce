---
title: Abonnementpläne
---

Mit Abonnementplänen können Sie wiederkehrende Abrechnungen für Ihre Produkte anbieten – ideal für Verbrauchsmaterialien, Dienstleistungen, kuratierte Boxen oder jedes Produkt, das Kunden regelmäßig kaufen. Dieser Leitfaden erklärt, wie Sie Pläne erstellen und konfigurieren, Preistufen einrichten, Testzeiträume hinzufügen und optionale Zusatzleistungen anhängen.

## Erste Schritte

Navigieren Sie in der Admin-Leiste zu **Abonnements > Abonnementpläne**. Die Planliste zeigt alle Ihre Pläne mit ihrem Preismodell, der Anzahl aktiver Abonnenten und ihrem Sichtbarkeitsstatus an.

![Liste der Abonnementpläne](/static/core/admin/img/help/subscription-plans/plan-list.webp)

Um einen neuen Plan zu erstellen, klicken Sie auf die Schaltfläche **Mit Assistent erstellen** – dies öffnet den Planerstellungsassistenten, der Sie Schritt für Schritt durch die Einrichtung führt. Die danebenliegende Schaltfläche **+ Plan hinzufügen** öffnet ein leeres Formular für Händler, die alles manuell konfigurieren möchten.

Ein Plan allein ist nicht kaufbar – er ist eine Vorlage. Sobald Sie ihn hier erstellt haben, hängen Sie ihn an ein oder mehrere Produkte über den Reiter **Abonnements** des Produkts an (nur für Einfache, Variable und Digitale Produkte), damit Kunden tatsächlich abonnieren können. Siehe [Produkte als Abonnements verkaufen](/help/selling-products-as-subscriptions) für diesen Schritt.

## Der Plan-Editor

Wenn Sie einen vorhandenen Plan öffnen (klicken Sie auf seinen Namen oder das Bleistift-Symbol in der Liste), gelangen Sie zum Plan-Editor. Der Header zeigt den Plannamen, sein Preismodell, die Status-Badges **Aktiv**/**Inaktiv** und **Öffentlich**/**Privat** sowie das Erstellungsdatum an. Die beiden Schaltflächen in der oberen rechten Ecke des Headers speichern Ihre Änderungen – das Symbol mit dem Häkchen in einem Kreis speichert und kehrt zur Liste zurück, das einfache Häkchen speichert und lässt Sie auf der Seite, damit Sie mit der Bearbeitung fortfahren können.

Unter dem Header fasst eine Statistik-Leiste den Plan auf einen Blick zusammen: **Aktive Abonnements**, **Preistufen**, **Zusatzleistungen** und **Gesamteinnahmen**.

Der Rest des Formulars ist in fünf Registerkarten organisiert:

| Registerkarte | Inhalt |
|-----|-------------------|
| **Allgemein** | Planinformationen (Name, Slug, Beschreibung) und Status (aktiv/öffentlich) |
| **Preise** | Preiskonfiguration, Testzeitraum und Grenzen & Einschränkungen |
| **Stufen & Zusatzleistungen** | Die Editoren für Preistufen und Zusatzleistungen |
| **Lebenszyklus** | Kündigungsrichtlinie und Verhalten bei Planwechsel |
| **Erweitert** | Anbieter-Integration und Statistiken |

Die folgenden Abschnitte gehen auf die Einstellungen jeder Registerkarte ein. Wenn Sie einen völlig neuen Plan direkt über **+ Plan hinzufügen** (anstelle des Assistenten) erstellen, erscheinen dieselben Felder in einem einzelnen, scrollbaren Formular anstelle von Registerkarten – speichern Sie den Plan einmal und öffnen Sie ihn erneut, um den vollständigen Editor mit Registerkarten zu erhalten.

## Planinformationen (Registerkarte Allgemein)

Die Karte **Planinformationen** erfasst die Kernidentität Ihres Plans.

- **Planname** – Der Name, den Kunden beim Abonnieren sehen. Klicken Sie auf das Globus-Symbol, um Übersetzungen für andere Shop-Sprachen hinzuzufügen.
- **Slug** – Ein URL-freundlicher Bezeichner, der automatisch aus dem Namen generiert wird (z. B. `premium-plan`). Dies wird intern und in Integrationen verwendet.
- **Beschreibung** – Optionaler Text, der beschreibt, was der Plan enthält. Unterstützt Übersetzungen.

Die Karte **Status** auf derselben Registerkarte steuert die Schalter **Aktiv** und **Öffentlich** – siehe [Sichtbarkeit und Status](#visibility-and-status) unten.

![Registerkarte Allgemein des Plan-Editors](/static/core/admin/img/help/subscription-plans/edit-form-general-tab.webp)

## Preismodell (Registerkarte Preise)

Die Karte **Preiskonfiguration** steuert, wie die Preise für diesen Plan strukturiert sind:

| Preismodell | Geeignet für |
|---------------|----------|
| **Stufenbasierte Preise** | Angebot von monatlichen, vierteljährlichen und jährlichen Commitment-Optionen mit Rabatten für längere Laufzeiten |
| **Mengenbasiert** | Preise pro Sitzplatz oder pro Benutzer, bei denen sich der Gesamtbetrag mit der Menge skaliert (z. B. Team-Lizenzen) |
| **Fester Preis** | Ein einzelner fester Preis ohne Variationen |

Für **Mengenbasierte** Pläne aktivieren Sie **Menge erlauben** und setzen die **Mindestmenge** (erforderliche Mindestanzahl an Sitzplätzen) und optional eine **Maximalmenge**, um zu begrenzen, wie viele Sitzplätze ein Abonnent kaufen kann.

[![](https://dash.spwig.com/static/core/admin/img/help/subscription-plans/edit-form-pricing-tab.webp)](/static/core/admin/img/help/subscription-plans/edit-form-pricing-tab.webp)

## Preisstufen (Registerkarten "Stufen & Zusatzleistungen")

Preisstufen definieren die Zahlungshäufigkeit und Rabattoptionen, die Kunden für diesen Plan erhalten können. Fügen Sie sie im **Preisstufen**-Kartenfeld auf dem **Stufen & Zusatzleistungen**-Tab hinzu, neben dem **Zusatzleistungen**-Editor.

Jede Stufe hat diese Felder:

- **Stufenname** — Die Bezeichnung, die Kunden angezeigt wird (z. B. `Monatlich`, `Jährlich - 20% sparen`). Wird für Übersetzungen unterstützt.
- **Rechnungszyklus** — Wie oft der Kunde berechnet wird: Täglich, Wöchentlich, Monatlich, Quartalsweise, Halbjährlich oder Jährlich.
- **Rechnungsintervall** — Der Multiplikator für den Rechnungszyklus. Auf `2` setzen, um alle 2 Monate zu berechnen.
- **Rabattprozentsatz** — Der Rabatt, der auf den Produktpreis für diese Stufe angewandt wird. Auf `0` setzen, um den Vollpreis zu erhalten, oder auf `20`, um 20 % Rabatt zu gewähren. Dieser Rabatt wird zusätzlich zu jedem Verkaufspreis auf dem Produkt selbst angewandt.
- **Standardstufe** — Eine Stufe als Standard markieren, um sie für Kunden vorzuselektieren, wenn sie die Abonnementoptionen ansehen.

Der Rabatt gilt ab dem ersten Rechnungszyklus des Kunden, nicht nur bei Verlängerungen – eine Stufe mit 20 % Rabatt berechnet 20 % ab dem ersten Tag (oder vom ersten Zahlungsvorgang nach einem Testzeitraum, falls der Plan einen hat).

### Beispiel: Stufenplan mit drei Optionen

Für ein "Kaffee-Club"-Abonnement:

| Stufenname | Rechnungszyklus | Rabatt |
|-----------|---------------|----------|
| Monatlich | Monatlich | 0% |
| Quartalsweise - 10% sparen | Quartalsweise | 10% |
| Jährlich - 20% sparen | Jährlich | 20% |

## Zusatzleistungen des Plans (Registerkarten "Stufen & Zusatzleistungen")

Zusatzleistungen sind optionale Extras, die Abonnenten an ihren Plan anhängen können. Fügen Sie sie im **Zusatzleistungen**-Kartenfeld direkt unter den Preisstufen auf derselben Registerkarte hinzu:

- **Zusatzleistungsname** — Der Name, der Kunden angezeigt wird. Wird für Übersetzungen unterstützt.
- **Beschreibung** — Was die Zusatzleistung bietet.
- **Preis** — Kosten der Zusatzleistung.
- **Zahlungshäufigkeit** — Ob die Zusatzleistung **Pro Rechnungszyklus** (wiederkehrend) oder **Einmalig** bei Abonnementbeginn berechnet wird.
- **Menge erlauben** — Aktivieren, um Kunden zu ermöglichen, mehrere Einheiten der Zusatzleistung zu kaufen.
- **Erforderlich** — Dieses Feld markieren, um die Zusatzleistung automatisch auf allen neuen Abonnements zu beinhalten. Erforderliche Zusatzleistungen können von Kunden nicht entfernt werden.

[![](https://dash.spwig.com/static/core/admin/img/help/subscription-plans/edit-form-tiers-addons-tab.webp)](/static/core/admin/img/help/subscription-plans/edit-form-tiers-addons-tab.webp)

## Probeperioden (Registerkarte "Preis")

Eine Probeperode ermöglicht es Kunden, Ihr Abonnement vor der ersten vollen Gebühr auszuprobieren. Konfigurieren Sie dies im **Probeperioden**-Kartenfeld unter dem **Preis-Setup**:

- **Probeperioden (Tage)** — Anzahl der kostenlosen Probetage. Auf `0` setzen, um Probephasen zu deaktivieren. Maximal sind 365 Tage.
- **Probepreis** — Optionaler reduzierter Preis während der Probephase (z. B. $1 für den ersten Monat). Leer lassen, um eine vollständig kostenlose Probephase zu gewährleisten.

## Begrenzungen und Einschränkungen (Registerkarte "Preis")

Das **Begrenzungen & Einschränkungen**-Kartenfeld, das ebenfalls auf der Registerkarte "Preis" ist, enthält:

- **Maximale Rechnungszyklen** — Die Gesamtanzahl der Rechnungszyklen, bevor das Abonnement automatisch endet. Leer lassen, um unbegrenzte wiederkehrende Gebühren zu ermöglichen. Nützlich für Ratenpläne oder zeitlich begrenzte Abonnements.

**Einrichtungsgebühr** und **Sortierreihenfolge** sind nicht Teil dieses Kartenfeldes – sie werden einmalig festgelegt, wenn Sie den Plan über den **Wizard erstellen**-Fluss erstellen, und können danach nicht mehr über das Bearbeitungsbildschirm geändert werden. Wenn Sie einen dieser Werte anpassen müssen, deaktivieren Sie den Plan und erstellen Sie ihn erneut mit dem Wizard, anstatt den vorhandenen zu bearbeiten. Beachten Sie, dass Einrichtungsgebühren in dieser Version noch nicht automatisch bei der Kasse berechnet werden – behandeln Sie das Feld als reserviert für ein zukünftiges Update anstelle eines funktionierenden Gebühren.

## Stornierungsbedingungen (Registerkarte "Lebenszyklus")

Kontrollieren Sie, wie Kunden ihr Abonnement stornieren können, im **Stornierungsbedingungen**-Kartenfeld:

| Richtlinie | Beschreibung |
|--------|-------------|
| **Jederzeit kündbar** | Kunden können jederzeit sofort kündigen |
| **Kündigung am Ende der Periode** | Die Kündigung wird am Ende des bezahlten Zeitraums wirksam — Kunden behalten den Zugang bis zum Ablauf |
| **Mindestverpflichtung erforderlich** | Kunden müssen eine Mindestanzahl an Abrechnungszyklen abschließen, bevor sie kündigen können |

Zusätzliche Einstellungen:

- **Mindestverpflichtung (Zyklen)** — Bei Verwendung der Verpflichtungsrichtlinie die erforderliche Anzahl an Abrechnungszyklen festlegen (z. B. `3` für eine Mindestlaufzeit von 3 Monaten).
- **Kündigungsfrist (Tage)** — Tage des fortgesetzten Zugangs nach einem Zahlungsausfall, bevor das Abo ausgesetzt wird. Auf `0` setzen für sofortige Aussetzung.
- **Wiederaktivierungsfrist (Tage)** — Tage nach der Kündigung, in denen ein Kunde sein Abo ohne erneute Anmeldung von Grund auf wieder aktivieren kann.

## Verhalten bei Planwechsel (Registerkarte Lebenszyklus)

Die Karte **Verhalten bei Planwechsel**, unterhalb der Kündigungsrichtlinie, steuert, was passiert, wenn Kunden zwischen Plänen auf- oder absteigen:

- **Verhalten bei Upgrade** — Auf **Sofort** (proratisierter Betrag wird jetzt berechnet) oder **Bei Verlängerung** (Wechsel am nächsten Abrechnungsdatum) setzen.
- **Verhalten bei Downgrade** — Auf **Sofort** (Gutschrift auf die nächste Rechnung) oder **Bei Verlängerung** (Wechsel am nächsten Abrechnungsdatum) setzen.

![Lebenszyklus-Registerkarte des Plan-Editors](/static/core/admin/img/help/subscription-plans/edit-form-lifecycle-tab.webp)

## Registerkarte Erweitert

Die Registerkarte **Erweitert** enthält Einstellungen, die im Tagesgeschäft selten benötigt werden:

- **Anbieterintegration** — Diesen Plan mit Plan-/Preis-IDs Ihrer Zahlungsanbieter zuordnen (z. B. `{"stripe": "price_xxx", "paypal": "P-xxx"}`), für Stores, die Abonnements nativ über den Anbieter und nicht über die eigene Abrechnungsmaschine von Spwig verwalten.
- **Statistiken** — Nur lesbare Werte: **Aktive Abonnements**, **Gesamteinnahmen** und die Zeitstempel **Erstellt am** / **Aktualisiert am** des Plans. Diese spiegeln die Statistikzeile oben auf der Seite wider.

![Erweiterte Registerkarte des Plan-Editors](/static/core/admin/img/help/subscription-plans/edit-form-advanced-tab.webp)

## Sichtbarkeit und Status (Registerkarte Allgemein)

- **Aktiv** — Abhaken, um einen Plan zu deaktivieren, sodass keine neuen Abonnements erstellt werden können. Bestehende Abonnements sind nicht betroffen.
- **Öffentlich** — Abhaken, um den Plan auf kundenorientierten Seiten zu verstecken (nützlich für interne oder veraltete Pläne, auf denen bestehende Abonnenten verbleiben).

## Tipps

- Verwenden Sie eine **Testphase**, um Zögern zu reduzieren — selbst eine kurze 7-tägige kostenlose Testphase kann die Konversionsraten bei Abo-Produkten erheblich verbessern.
- Richten Sie **drei Preiskategorien** (monatlich, vierteljährlich, jährlich) mit steigenden Rabatten ein, um jährliche Verpflichtungen zu fördern und Ihren Cashflow zu verbessern.
- Setzen Sie bei dienstleistungsbezogenen Abonnements die **Kündigungsrichtlinie** auf **Kündigung am Ende der Periode**, damit Kunden den Zugang während ihres bezahlten Zeitraums behalten — dies wirkt fair und reduziert Chargebacks.
- Halten Sie die **Kündigungsfrist** bei 3–7 Tagen für Zahlungsausfälle. Dies gibt Kunden Zeit, ihre Zahlungsmethode zu aktualisieren, bevor sie den Zugang verlieren.
- Verwenden Sie die **Erforderlich**-Markierung für Add-ons sparsam — nur für Dinge, die wirklich obligatorisch sind (z. B. eine Servicevereinbarung), nicht als Möglichkeit, Preise aufzublähen.
- Deaktivieren Sie Pläne ohne Abonnenten, anstatt sie zu löschen — dies bewahrt historische Daten für Kunden, die zuvor abonniert haben.
