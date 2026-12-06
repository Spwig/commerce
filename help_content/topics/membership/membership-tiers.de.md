---
title: Einrichten von Mitgliedsstufen
---

Eine Stufe ist der Baustein Ihres Mitgliedschaftsprogramms. Sie definiert, was Mitglieder dieser Stufe zahlen, ob der Beitritt etwas kostet, ob Kunden sofort beitreten oder Ihre Genehmigung benötigen und wie viele Einladungen ein Mitglied vergeben kann. Dieser Leitfaden erklärt jedes Feld im Stufenformular.

Navigieren Sie zu **Mitgliedschaft > Stufen** und klicken Sie auf **Mitgliedschaftsstufe hinzufügen** (oder **Neue Stufe** vom Dashboard aus).

![Mitgliedschaftsstufen-Formular](/static/core/admin/img/help/membership-tiers/membership-tier-form.webp)

## Grundlegende Angaben

| Feld | Beschreibung |
|---|---|
| **Name** | Bezeichnung der Stufe, die Kunden angezeigt wird (z. B. `VIP`, `Trade`, `Friends & Family`) |
| **Slug** | URL-freundliche Kennung, wird automatisch aus dem Namen ausgefüllt |
| **Beschreibung** | Optionale Hinweise, die Kunden auf der Seite Meine Mitgliedschaft angezeigt werden |
| **Rang** | Höhere Zahlen haben Vorrang – siehe [Mitgliedschaftsübersicht](membership-overview), warum dies wichtig ist |
| **Symbol** | Eine Font Awesome-Symbolklasse (z. B. `fa-crown`), die auf dem Abzeichen der Stufe verwendet wird |
| **Farbe** | Eine Hex-Farbe (z. B. `#C9A227`), die für das Abzeichen der Stufe verwendet wird |
| **Aktiviert** | Abhaken, um die Stufe zu pausieren – Mitglieder behalten ihren Status, aber niemand kann neu beitreten und der Rabatt wird nicht mehr angeboten |

## Preisgestaltung

Das Feld **Preisgestaltungsmodus** bestimmt, wie (und ob) diese Stufe einen besseren Preis als alle anderen erhält:

| Modus | Funktion |
|---|---|
| **Keine Mitgliederpreise** | Die Stufe existiert rein für den Zugang mit Beschränkungen – keine Preisänderung |
| **Prozentsatz vom regulären Preis** | Jedes berechtigte Produkt wird um den von Ihnen festgelegten **Rabattprozentsatz** (0–100) reduziert |
| **Preisliste pro Produkt** | Sie legen für jedes Produkt einzeln einen expliziten Preis fest, unter **Mitgliedschaft > Mitgliederpreise** |

Wenn Sie **Prozentsatz vom regulären Preis** wählen, füllen Sie **Rabattprozentsatz** aus – zum Beispiel `15` für 15 % Rabatt. Wenn Sie **Preisliste pro Produkt** wählen, wird das Feld für den Rabattprozentsatz ignoriert; stattdessen gehen Sie zu [Nur für Mitglieder: Preise](member-pricing), um die Preise Produkt für Produkt festzulegen.

Eine Stufe steuert die **Preisgestaltung** und wer qualifiziert ist – sie enthält keine eigenen Sichtbarkeitseinstellungen. Ob ein Nicht-Mitglied ein Produkt sehen oder kaufen kann, wird separat, pro Produkt (oder store-weit) unter **Mitgliedschaft > Produktbeschränkungen** konfiguriert und kann optional eine bestimmte Stufe erfordern – siehe [Nur für Mitglieder: Beschränkungen](membership-gates).

## Bezahlte Mitgliedschaft

Haken Sie **Bezahlte Mitgliedschaft** an, um diese Stufe als wiederkehrendes Abo anzubieten, anstatt sie kostenlos zu gewähren. Sobald Sie dies angedeutet haben, wählen Sie einen **Abo-Plan** aus dem Dropdown-Menü – dies ist derselbe Abo-Plan-Motor, der auch an anderen Stellen in Spwig verwendet wird (siehe [Abo-Pläne](subscription-plans)). Ein Kunde tritt einer bezahlten Stufe bei, indem er sich für diesen Plan abonniert; Spwig gewährt und widerruft die Mitgliedschaft dann automatisch, wenn sich der Status des Abonnements ändert – Sie müssen nichts weiter tun, um sie synchron zu halten. Siehe [Kunden in Mitglieder umwandeln](managing-members), um genau zu erfahren, wie das funktioniert und wie Sie eine bezahlte Stufe einem Kunden manuell noch immer kostenlos gewähren können.

Lassen Sie **Bezahlte Mitgliedschaft** abgehakt für eine kostenlose Stufe – Kunden können mit einem Klick selbst beitreten.

## Beitritt und Einladungen

Dieser Abschnitt steuert, wie Kunden in die Stufe eintreten.

| Feld | Beschreibung |
|---|---|
| **Genehmigung für Beitritt erforderlich** | Kunden können einer kostenlosen Stufe nicht direkt beitreten. Sie klicken auf **Zugang anfordern** und Sie genehmigen oder lehnen sie unter **Mitgliedschaft > Anfragen** ab. Lassen Sie es abgehakt, damit Kunden kostenlosen Stufen sofort beitreten können. Es hat keine Auswirkung auf bezahlte Stufen, denen man durch ein Abo beitritt. |
| **Einladungsquote für Mitglieder** | Wie viele Einladungen jedes Mitglied dieser Stufe gleichzeitig ausstehend haben kann. `0` (Standard) bedeutet, dass Mitglieder niemanden einladen können. |
| **Mitgliedseinladungen erfordern Genehmigung** | Wenn angedeutet, geht ein Freund, der die Einladung eines Mitglieds annimmt, in Ihre Genehmigungs-Warteschlange, anstatt sofort Mitglied zu werden. |

Siehe [Genehmigen von Mitgliedschaftsanfragen](membership-requests) und [Einladen von Personen in eine Mitgliedschaftsstufe](membership-invitations) für die vollständigen Workflows.

## Links und Metadaten

Der zusammengebrochene **Links**-Abschnitt enthält einen optionalen **Verknüpften Treuegrad** – eine Kreuzreferenz zu einem Grad in Ihrem Treuepunkte-Programm, ausschließlich für Ihre Buchhaltung; es wird nicht automatisch synchronisiert.

Der zusammengebrochene **Meta**-Abschnitt zeigt die interne Referenz-UUID des Grad und Zeitstempel an, die Sie normalerweise nicht berühren müssen.

## Tipps

- Geben Sie einem bezahlten Grad einen Abrechnungsintervall, das mit dem entspricht, wie Sie Mitglieder tatsächlich halten möchten – monatlich ist am einfachsten, um zu beginnen, und am einfachsten zu ändern, wenn die Preise angepasst werden müssen.
- Ein Grad mit **Preismodus** auf **Kein Mitgliederpreis** ist immer noch nützlich – verwenden Sie es für einen reinen Zugangsgrad, wie z. B. "Frühbucherzugang", der über Produkt-Tore, nicht über Preis, abgesperrt ist.
- Wählen Sie Reihenfolgennummern mit Lücken (10, 20, 30) anstelle aufeinanderfolgender Nummern, damit Sie später einen neuen Grad zwischen zwei bestehende einfügen können, ohne alles neu zu nummerieren.
- Das Ändern des Preismodus oder des Rabattprozentsatzes eines Grades tritt sofort für jedes bestehende Mitglied dieses Grad in Kraft – es ist nicht notwendig, individuelle Mitgliedschaften erneut zu speichern.
- Die bestehenden Mitglieder eines deaktivierten Grad behalten ihren Mitgliedsstatus, aber [Mitgliederpreisgestaltung](member-pricing) und [Mitgliedertore](membership-gates) behandeln sie beide nicht mehr als qualifizierend – deaktivieren Sie einen Grad nur, wenn Sie bereit sind, dies zu tun.