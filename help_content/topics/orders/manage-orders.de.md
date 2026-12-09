---
title: Bestellungen verwalten
---

Dieser Leitfaden behandelt alles, was Sie zur Verwaltung von Kundenbestellungen benötigen – vom Überprüfen neuer Bestellungen über die Versandabwicklung bis hin zur Bearbeitung von Rückerstattungen.

## Bestellliste

Navigieren Sie in der Seitenleiste zu **Bestellungen > Alle Bestellungen**, um alle Bestellungen anzuzeigen. Die Liste zeigt die Bestellnummer, den Status, den Kunden, den Gesamtbetrag und das Datum jeder Bestellung.

![Bestellliste](/static/core/admin/img/help/manage-orders/order-list.webp)

Verwenden Sie die Filter oben, um Bestellungen nach Status, Datumsbereich einzugrenzen oder nach Bestellnummer oder Kundenname zu suchen.

## Bestelldetails

Klicken Sie auf eine beliebige Bestellung, um deren Detailseite zu öffnen. Hier finden Sie alle Informationen zur Bestellung, aufgeteilt in klare Abschnitte.

![Bestelldetails](/static/core/admin/img/help/manage-orders/order-detail.webp)

### Bestellinformationen

Der obere Abschnitt zeigt:

- **Bestellnummer** — Die eindeutige Kennung für diese Bestellung
- **Status** — Aktueller Bestellstatus (Ausstehend, In Bearbeitung, Versendet, Geliefert, Storniert, Erstattet)
- **Zahlung** — Zahlungsstatus (Unbezahlt, Teilweise bezahlt, Bezahlt, Erstattet, Teilweise erstattet, Fehlgeschlagen, Ausstehend)
- **Quelle** — Wie der Kunde auf Sie aufmerksam geworden ist: Direkt, Empfehlung, E-Mail, Social Media, Treueprogramm, Organische Suche, UTM-Kampagne
- **Test** — Ein TEST-Badge erscheint bei Bestellungen, die über Sandbox- oder Test-Zahlungskonten getätigt wurden
- **Kunde** — Name und E-Mail-Adresse des Kunden, der die Bestellung aufgegeben hat
- **Erstellt** — Wann die Bestellung aufgegeben wurde

### Bestellpositionen

Der Abschnitt Positionen listet alles auf, was der Kunde bestellt hat:

- Produktname und SKU
- Bestellte Menge
- Einzelpreis und Zeilensumme
- Alle angewendeten Rabatte

### Zahlungsdetails

Zeigt die verwendete Zahlungsmethode, die Transaktions-ID und den Zahlungsstatus. Für Bestellungen, die auf Zahlung warten, können Sie hier den Status des Zahlungsdienstleisters verfolgen.

#### Teilweise bezahlte Bestellungen

Eine Bestellung ist **Teilweise bezahlt**, wenn eine Zahlung eingegangen ist, aber den Gesamtbetrag nicht abdeckt. Dies bedeutet in der Regel, dass eine Geschenkkarte oder ein Guthaben, das auf die Bestellung angerechnet wurde, nicht mehr dafür verfügbar ist, zum Beispiel weil der Kunde seinen Warenkorb geändert und es für eine neuere Bestellung verwendet hat. **Bezahlt** zeigt an, was Sie erhalten haben.

Versenden Sie die Bestellung noch nicht. Öffnen Sie deren Notizen, um zu sehen, wie viel noch offen ist, und führen Sie dann eines der folgenden Schritte aus:

- **Restbetrag einziehen** — Vereinbaren Sie den fehlenden Betrag mit dem Kunden. Wenn Sie ihn erhalten haben, klicken Sie auf **Als bezahlt markieren** und erfassen Sie, wie bezahlt wurde.
- **Zahlung erstatten** — Erstattet Sie in der Spwig Merchant App.

Sie finden diese Bestellungen unter **Zahlung ausstehend** oben in der Bestellliste.

#### Hinweise zu ungewöhnlichen Zahlungen

Spwig fügt einer Bestellung eine private Notiz hinzu, wenn eine Zahlung Ihre Aufmerksamkeit erfordert. Kunden können diese Notizen nicht sehen. Sie erhalten eine, wenn:

- eine Bestellung nur teilweise bezahlt ist
- eine Zahlung für eine Bestellung eingeht, die bereits storniert wurde
- eine Zahlung für eine Bestellung eingeht, die der Kunde durch eine neuere ersetzt hat
- eine zweite Zahlung für eine Bestellung eingeht, die bereits bezahlt wurde. Erstattet Sie diese in dem Dashboard Ihres Zahlungsdienstleisters, da sie nicht zu den Zahlungen der Bestellung in Spwig gehört.

### Lieferadresse

Die Lieferadresse des Kunden. Wenn die Rechnungsadresse abweicht, werden beide angezeigt.

Die vom Kunden gewählte Versandmethode, wie z. B. Expressversand oder Abholung vor Ort, wird neben den Versandkosten in den Bestellsummen angezeigt. Bestellungen, die vor Spwig 1.9.1 aufgegeben wurden, zeigen diese nicht an.

## Bestelllebenszyklus

Bestellungen durchlaufen typischerweise diese Status:

1. **Ausstehend** — Neue Bestellung erhalten, wartet auf Zahlungsbestätigung
2. **In Bearbeitung** — Zahlung bestätigt, Vorbereitung auf den Versand
3. **Versendet** — Bestellung mit Sendungsverfolgungsinformationen versendet
4. **Geliefert** — Kunde hat die Bestellung erhalten
5. **Storniert** — Bestellung vor der Erfüllung storniert
6. **Erstattet** — Bestellung wurde erstattet

## Bestellung bearbeiten

### 1. Bestellung überprüfen

Stellen Sie sicher, dass:

- Artikel und Mengen korrekt sind
- Die Lieferadresse vollständig ist
- Die Zahlung eingegangen ist
- Alle Kundennotizen berücksichtigt wurden

### 2. Versand erstellen

Um die Bestellung zu versenden:

1.

Klicken Sie auf der Bestelldetailseite auf **Versand erstellen**
2.

Wählen Sie aus, welche Artikel enthalten werden sollen (für Teilversand nur einige Artikel auswählen)
3.

Wählen Sie den Versanddienstleister und den Service
4.

Geben Sie die Sendungsverfolgungsnummer ein
5.

Klicken Sie auf **Versand speichern**

Der Bestellstatus wird automatisch auf **Versandt** aktualisiert und der Kunde erhält eine Versandbenachrichtigungs-E-Mail mit Verfolgungsinformationen.

### 3. Als zugestellt markieren

Sobald der Kunde die Zustellung bestätigt oder die Sendungsverfolgung die Zustellung anzeigt, aktualisieren Sie den Status auf **Zugestellt**.

## Bestellaktionen

### Hinzufügen von Notizen

Fügen Sie interne Notizen oder für den Kunden sichtbare Nachrichten hinzu:

1. Scrollen Sie auf der Bestelldetailseite zum Bereich **Notizen**
2. Geben Sie Ihre Nachricht ein
3. Wählen Sie aus, ob es sich um eine interne Notiz (nur für Mitarbeiter) oder um eine Kundenbenachrichtigung handelt
4. Klicken Sie auf **Notiz hinzufügen**

Für den Kunden sichtbare Notizen lösen eine E-Mail-Benachrichtigung aus.

### Erstattung bearbeiten

Sie können eine Bestellung an drei Stellen erstatten:

- **In der Spwig Merchant-App** — Öffnen Sie die Bestellung und erstatten Sie den gesamten Betrag oder einen Teilbetrag. Das Geld wird auf dem Weg zurückgeführt, auf dem es bezahlt wurde: zuerst auf Geschenkkarten und Guthaben im Geschäft, dann auf die Karte oder den Zahlungsdienstleister.
- **An der Kasse** — Erstatten Sie die gesamte Bestellung oder einzelne Artikel. Der Kassierer kann Bargeld aushändigen oder das Geld auf die Karte, die Geschenkkarte oder den Zahlungsdienstleister zurücküberweisen, von dem es stammt.
- **Im Admin-Bereich** — Gehen Sie zu **Bestellungen > Erstattungen**. Verwenden Sie dies, um Erstattungen abzuschließen und die Erstattungen zu erfassen, die Sie selbst geleistet haben.

Spwig zählt alle zusammen, sodass Sie nicht mehr erstatten können, als der Kunde bezahlt hat. Der Kunde erhält für jede Erstattung eine E-Mail. Wenn Sie eine Bestellung vor dem Versand vollständig erstatten, ändert sich ihr Status zu **Erstattet** und ihre Artikel können erneut verkauft werden.

Erstatten Sie Online-Zahlungen in Spwig, nicht im Dashboard Ihres Zahlungsdienstleisters. Spwig sieht Erstattungen, die Sie dort vornehmen, nicht.

#### Erfassen einer Erstattung, die Sie selbst geleistet haben

Führen Sie dies aus, wenn Sie dem Kunden außerhalb von Spwig erstattet haben, beispielsweise per Banküberweisung oder an einem separaten Kartenterminal:

1. Gehen Sie zu **Bestellungen > Erstattungen** und klicken Sie auf **Erstattung hinzufügen**
2. Wählen Sie die Bestellung, den Grund und den Betrag
3. Setzen Sie den Status auf **Abgeschlossen**
4. Speichern

#### Wenn der Zahlungsdienstleister nicht antwortet

Manchmal ist nicht klar, ob der Dienstleister eine Erstattung geleistet hat, beispielsweise weil die Verbindung abgebrochen ist. Die Erstattung verbleibt dann in **In Bearbeitung** und Spwig teilt Ihnen mit, was zu tun ist:

- **Erstatten Sie denselben Betrag erneut.** Spwig schließt dieselbe Erstattung ab und der Kunde wird nicht doppelt bezahlt. Dies funktioniert bei den meisten Dienstleistern für 20 Stunden.
- **Oder schauen Sie im Dashboard des Dienstleisters nach.** Gehen Sie dann zu **Bestellungen > Erstattungen**, wählen Sie die Erstattung aus und wählen Sie die Aktion, die angibt, ob der Dienstleister sie geleistet hat.

Bis dahin können Sie für diese Bestellung keine weitere Erstattung vornehmen.

### Stornieren einer Bestellung

Zum Stornieren:

1. Klicken Sie auf **Bestellung stornieren**
2. Wählen Sie einen Stornierungsgrund
3. Wählen Sie aus, ob die Artikel wieder auf Lager genommen werden sollen
4. Bestätigen

Der Kunde wird automatisch benachrichtigt und eine Erstattung wird eingeleitet, wenn bereits bezahlt wurde.

Artikel, die Sie noch nicht versandt haben, können sofort erneut verkauft werden. Wenn Sie versehentlich storniert haben, setzen Sie die Bestellung auf **Ausstehend** oder **In Bearbeitung** zurück, und Spwig reserviert ihre Artikel erneut. Wenn dann zu wenige übrig sind, erhält die Bestellung eine private Notiz.

Wenn die Bestellung unbezahlt ist, storniert Spwig auch die Zahlung bei Ihrem Zahlungsdienstleister, sodass der Kunde sie nicht mehr bezahlen kann. Die Artikel gehen zurück auf Lager und Geschenkkarten können wieder verwendet werden. Gutschein-Codes können wieder verwendet werden, sobald der Dienstleister bestätigt hat, dass die Zahlung storniert wurde. Wenn die Zahlung kurz vor der Stornierung eingegangen ist, teilt Spwig Ihnen dies mit und behält die Bestellung bei.

### Bestellungen, die nie bezahlt werden

Manche Kunden beginnen eine Online-Zahlung und schließen sie nicht ab. Spwig storniert diese Bestellungen etwa 24 Stunden nach Beginn der Zahlung, damit die Artikel und Gutschein-Codes wieder frei sind. Dies geschieht nur, wenn der Zahlungsdienstleister bestätigt, dass die Bestellung nicht mehr bezahlt werden kann. Bestellungen, die auf Bargeld oder Banküberweisung warten, werden nie automatisch storniert.

## Massenaktionen

Von der Bestellliste aus können Sie mehrere Bestellungen auswählen und Massenaktionen anwenden:


- **Als in Bearbeitung / Versand / Geliefert / Storniert markieren** — Bestellungen sofort auf den ausgewählten Status verschieben
- **Als Bezahlt / Unbezahlt / Zahlung ausstehend markieren** — Zahlungsstatus mehrerer Bestellungen gleichzeitig aktualisieren
- **Versandbeleg erstellen** — Druckbaren Versandbeleg für ausgewählte Bestellungen erstellen
- **Geschäftliche Rechnungen erstellen** — Geschäftliche Rechnungen erstellen (nützlich für internationale Sendungen)
- **Zollformulare erstellen** — Zollerklärungsformulare für grenzüberschreitende Bestellungen erstellen
- **Lizenzen erstellen** — Manuelle Auslösung der Lizenzerstellung für digitale Produkte

## Versanddokumente

Sobald für eine Bestellung ein Versand erstellt wurde, stehen Versanddokumente im **Dokumente**-Abschnitt auf der Bestelldetailseite zur Verfügung:

- **Versandbeleg** — Druckbare Liste der Artikel im Versand
- **Geschäftliche Rechnung** — Für internationale Bestellungen erforderlich
- **Zollformular** — Zollerklärung für grenzüberschreitende Sendungen

Dokumente können als PDF von der Bestelldetailseite heruntergeladen werden oder in der Masse aus der Bestellübersicht generiert werden.

## Bestellbenachrichtigungen

Kunden erhalten automatisch E-Mails zu Schlüsselstufen:

- **Bestellbestätigung** — Sofort nach Bestellung
- **Zahlungseingang** — Wenn die Zahlung bestätigt wird
- **Versandbenachrichtigung** — Wenn ein Versand erstellt wird (enthält Tracking-Link)
- **Lieferbestätigung** — Wenn als geliefert markiert wird

E-Mail-Vorlagen in **Einstellungen > E-Mail-Konfiguration** konfigurieren.

## Tipps

- Verarbeiten Sie täglich Bestellungen, um schnelle Versandzeiten zu gewährleisten.
- Verwenden Sie die Statusfilter, um sich auf Bestellungen zu konzentrieren, die Aufmerksamkeit benötigen (Ausstehend und In Bearbeitung).
- Fügen Sie interne Notizen hinzu, um besondere Handhabungsanforderungen zu verfolgen.
- Bei hohem Bestellaufkommen verwenden Sie Massenaktionen, um mehrere Bestellungen gleichzeitig zu aktualisieren.
- Richten Sie Versandregeln ein, um die Automatisierung der Versandartenauswahl basierend auf Bestellgewicht und Zielort zu ermöglichen.