---
title: Kunden in Mitglieder umwandeln
---

Ein Kunde wird auf fünf Arten zu einem Mitglied: Sie gewähren es ihm von der Kundenliste aus, er schließt sich selbst einer kostenlosen Stufe an, er abonniert den Plan einer kostenpflichtigen Stufe, er akzeptiert eine Einladung oder er beantragt Zugriff und Sie genehmigen diesen. Dieser Leitfaden behandelt die ersten drei im Detail und fasst die anderen zusammen, sowie wie man den Status einer Mitgliedschaft liest.

## Gewähren einer Mitgliedschaft aus dem Adminbereich

Navigieren Sie zu **Kunden > Alle Kunden**, wählen Sie einen oder mehrere Kunden mit den Kontrollkästchen aus, wählen Sie **In Mitglied umwandeln** aus dem **Aktion**-Dropdown-Menü und klicken Sie auf **Los**.

![Kunden in Mitglieder umwandeln](/static/core/admin/img/help/managing-members/convert-to-member.webp)

Wählen Sie auf dem Bestätigungsbildschirm die zu gewährende **Mitgliedschaftsstufe** und klicken Sie auf **Mitgliedschaft gewähren**. Einige Dinge, die Sie wissen sollten:

- **Kostenpflichtige Stufen können als Kompensation gewährt werden.** Die Auswahl einer kostenpflichtigen Stufe hier gewährt sie direkt, ohne dass der Kunde durch den Checkout oder ein Abo geht – sie wird im Stufen-Auswahlmenü als "wird als Kompensation gewährt" markiert. Verwenden Sie dies für Werbe-Mitgliedschaften, Pressemuster oder Kulanzgesten.
- **Bereits aktive Mitglieder der gewählten Stufe werden übersprungen.** Wenn Sie einen Kunden auswählen, der bereits eine aktive Mitgliedschaft in der Stufe besitzt, die Sie auswählen, lässt Spwig seinen Datensatz unverändert, anstatt ihn zu duplizieren oder zurückzusetzen – Sie sehen eine Zusammenfassung, wie viele gewährt und wie viele übersprungen wurden.
- **Das Gewähren einer anderen Stufe verschiebt den Kunden in diese.** Wenn ein ausgewählter Kunde bereits einer anderen Stufe angehört, verschiebt diese Aktion ihn in die neu gewählte Stufe.

Jede auf diese Weise gewährte Mitgliedschaft wird im Admin-Audit-Protokoll aufgezeichnet, einschließlich wer sie gewährt hat und wann.

## Selbstbedienungs-Mitgliedschaft

Kunden verwalten ihre eigene Mitgliedschaft unter **Konto > Meine Mitgliedschaft** (`/account/membership/`), erreichbar von ihrem Kontodashboard, sobald sie angemeldet sind.

- **Kostenlose Stufen** zeigen eine **Kostenlos beitreten**-Schaltfläche. Ein Klick darauf aktiviert die Mitgliedschaft sofort – ohne Genehmigungsschritt, ohne Zahlung.
- **Kostenlose Stufen, die eine Genehmigung erfordern**, zeigen stattdessen eine **Zugriff anfordern**-Schaltfläche. Nach dem Klick sieht der Kunde **Anfrage ausstehend**, bis Sie entscheiden. Siehe [Genehmigen von Mitgliedschaftsanfragen](membership-requests).
- **Kostenpflichtige Stufen** zeigen eine **Abonnieren**-Schaltfläche, die den Kunden zum Produkt führt, das mit dem Abo-Plan dieser Stufe verknüpft ist. Sie schließen einen normalen Abo-Checkout ab; sobald Spwig dieses Abo als **Aktiv** (oder **Testphase**) markiert, wird die Mitgliedschaft automatisch gewährt – Sie müssen auf Ihrer Seite nichts tun.
- Wenn der Kunde bereits eine Mitgliedschaft besitzt, zeigt die Seite seine aktuelle Stufe und ein **Aktueller Plan**-Badge anstelle einer Beitritts-/Abonnement-Schaltfläche für diese Stufe.
- Mitglieder, deren Stufe ein Einladungs-Kontingent hat und die noch Einladungen übrig haben, sehen auch ein **Freund einladen**-Feld. Siehe [Einladen von Personen in eine Mitgliedschaftsstufe](membership-invitations).

## Einladungen

Sie können auch jemanden per E-Mail von **Mitgliedschaft > Einladungen** aus einladen. Sie erhalten einen Einmal-Link (gültig für 14 Tage) zur Akzeptanzseite von **Konto > Meine Mitgliedschaft** und werden zu einem Mitglied, wenn sie ihn akzeptieren. Siehe [Einladen von Personen in eine Mitgliedschaftsstufe](membership-invitations).

## Wie kostenpflichtige Mitgliedschaften mit Abonnements synchronisiert bleiben

Die Mitgliedschaft einer kostenpflichtigen Stufe ist ein Spiegelbild des Status ihres verknüpften Abonnements:

- Das Abo wird **Aktiv** oder tritt in eine **Testphase** → die Mitgliedschaft wird automatisch gewährt (oder reaktiviert).
- Das Abo ist **Storniert** oder **Abgelaufen** → die Mitgliedschaft läuft automatisch ab.

Diese Abrechnung wird jedes Mal ausgeführt, wenn der Abonnementsdatensatz gespeichert wird, daher gibt es keinen separaten Schritt zum "Synchronisieren" von Mitgliedschaften – ein storniertes Abo stoppt das Entsperren von Mitgliederpreisen und gesteuertem Zugriff, sobald die Stornierung wirksam wird.

## Verständnis des Mitgliedschaftsstatus

Jede Mitgliedschaft (**Mitgliedschaft > Mitglieder** oder der **Mitglieder**-Link auf dem Dashboard) zeigt einen von fünf Status an:

| Status | Bedeutung |
|---|---|
| **Frei** | Kein Tarif zugewiesen — der Standardzustand des Kunden |
| **Ausstehend** | Reserviert; derzeit erzeugt nichts diesen Status. Ein Kunde, der auf Genehmigung wartet, hat eine *Anfrage* (siehe **Mitgliedschaft > Anfragen**), keine ausstehende Mitgliedschaft. Sie wird **Aktiv**, sobald Sie sie genehmigen |
| **Aktiv** | Die Mitgliedschaft ist aktiv — der Kunde erhält Mitgliederpreise und besteht alle Prüfungen für seinen Tarif |
| **Abgelaufen** | Das Ablaufdatum der Mitgliedschaft ist überschritten, oder das verknüpfte Abo ist beendet |
| **Storniert** | Die Mitgliedschaft wurde ausdrücklich storniert |

Nur **Aktive** Mitgliedschaften (deren Ablaufdatum nicht überschritten wurde) zählen für Mitgliederpreise und Prüfungen — ein Kunde mit einem anderen Status wird genau wie ein Nichtmitglied behandelt.

## Tipps

- Verwenden Sie **In Mitglied umwandeln** für die Massenregistrierung — zum Beispiel, um Ihren bestehenden Top-Kunden auf einmal eine VIP-Kompensationsmitgliedschaft zu gewähren, indem Sie zuerst die Kundenliste filtern und dann alle Ergebnisse auswählen.
- Eine kompensatorische kostenpflichtige Mitgliedschaft verhält sich in Bezug auf Preise und Prüfungen identisch zu einer abonnierten — der einzige Unterschied ist, dass kein Abo ihr Ablaufdatum steuert, sodass sie aktiv bleibt, bis Sie sie ändern.
- Verweisen Sie Kunden in Ihren eigenen Onboarding-E-Mails oder Website-Bannern auf **Konto > Meine Mitgliedschaft** — dort können sie ihren Status einsehen und beitreten oder abonnieren, ohne Sie kontaktieren zu müssen.
- Wenn ein Kunde sagt, sein Mitgliederpreis wird nicht angezeigt, prüfen Sie zuerst seinen Status unter **Mitgliedschaft > Mitglieder** — ein **Abgelaufener** oder **Stornierter** Eintrag ist die häufigste Ursache.
- Delegieren Sie diesen gesamten Bereich an Support-Mitarbeiter, ohne sie zu vollständigen Admins zu machen — erteilen Sie die Berechtigungskategorie **Mitgliedschaft** unter **Mitarbeiterrollen**.