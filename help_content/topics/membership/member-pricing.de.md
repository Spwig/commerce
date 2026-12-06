---
title: 'Nur für Mitglieder: Preisgestaltung'
---

Nur für Mitglieder: Preisgestaltung bedeutet, dass ein angemeldetes Mitglied einer berechtigten Stufe einen niedrigeren Preis als alle anderen für ein berechtigtes Produkt sieht – und zahlt. Wie dieser niedrigere Preis berechnet wird, hängt vom **Preisgestaltungsmodus** der Stufe ab, der auf der [Mitgliedschaftsstufe](membership-tiers) selbst festgelegt ist.

## Die zwei Preisgestaltungsmodi

**Prozentsatz vom regulären Preis** – wird einmalig auf der Stufe festgelegt (z. B. `15` für 15 % Rabatt) und automatisch auf den regulären Preis jedes berechtigten Produkts angewendet. Dies ist die einfachste Option: keine produktbezogene Einrichtung erforderlich.

**Preisliste pro Produkt** – Sie legen einen expliziten Mitgliedspreis für jedes Produkt (oder sogar jede Variante) individuell unter **Mitgliedschaft > Mitgliedspreise** fest. Verwenden Sie dies, wenn ein fester Prozentsatz nicht passt – beispielsweise Großhandelspreise, die je nach Produktmarge und nicht nach einem einzelnen Rabattsatz variieren.

## Einrichtung einer Preisliste

Wenn der Preisgestaltungsmodus einer Stufe **Preisliste pro Produkt** ist, navigieren Sie zu **Mitgliedschaft > Mitgliedspreise** und fügen Sie für jedes Produkt, das Sie für diese Stufe preislich festlegen möchten, eine Zeile hinzu:

| Feld | Beschreibung |
|---|---|
| **Stufe** | Für welche Stufe dieser Preis gilt |
| **Produkt** | Das bewertete Produkt |
| **Variante** | Leer lassen, um das gesamte Produkt zu bewerten; festlegen, um stattdessen eine bestimmte Variante zu bewerten |
| **Mitgliedspreis** | Der Preis, den ein Mitglied dieser Stufe zahlt |
| **Aktiv** | Abhaken, um diese Zeile zu deaktivieren, ohne sie zu löschen |

Ein Produkt kann pro Stufe höchstens eine Zeile in der Preisliste haben (zusätzlich optional weitere Zeilen für bestimmte Varianten) – Spwig verhindert Duplikate für dieselbe Kombination aus Stufe/Produkt/Variante. Der **Mitgliedspreis** muss in der Basisswährung Ihres Shops eingegeben werden (festgelegt in den Seiteneinstellungen); Spwig wandelt ihn automatisch um, wenn ein Mitglied in einer anderen Währung einkauft.

Wenn eine Stufe mit Preisliste keine Zeile für ein Produkt hat, wird dieses Produkt für diese Stufe einfach nicht rabattiert – es gibt keinen Fallback-Rabatt.

## Die Regel, die Ihre Margen und Ihren Umsatz schützt

Unabhängig davon, welchen Preisgestaltungsmodus eine Stufe verwendet, wird einem Mitglied immer **der niedrigere Betrag zwischen dem regulären Verkaufspreis und dem Mitgliedspreis** berechnet – der Mitgliedsrabatt wird nie auf einen aktiven Sale aufgeschlagen, und ein Mitglied ist nie schlechter gestellt als ein Nichtmitglied. Konkret:

- Wenn ein Produkt nicht im Sale ist, sieht und zahlt das Mitglied seinen rabattierten Preis.
- Wenn ein Produkt einen tieferen Sale hat, als der Mitgliedsrabatt es ihm geben würde, erhält das Mitglied einfach den Sale-Preis – wie alle anderen.
- Wenn der Sale eines Produkts weniger tief ist als der Mitgliedsrabatt, erhält das Mitglied dennoch seinen Mitgliedspreis.

Dieser Vergleich – und der Preis, der einem Mitglied tatsächlich an der Kasse berechnet wird – wird überall dort auf dieselbe Weise aufgelöst, wo er angezeigt wird: Produktseiten, Warenkorb, Kasse und Bestellbestätigungen stimmen immer überein.

## Welche Produkte erhalten Mitgliedspreise

Mitgliedspreise gelten für **Einfache**, **Variable** und **Digitale** Produkte. Sie gelten **nicht** für Produktbündel, Geschenkkarten, anpassbare Produkte, konfigurierbare Produkte oder Buchungsprodukte – diese Produkttypen werden über eigene Preisgestaltungspfade abgerechnet, die derzeit keinen Mitgliedsrabatt unterstützen. Wenn Sie einen nur für Mitglieder verfügbaren Vorteil für einen dieser Produkttypen benötigen, erwägen Sie stattdessen, den Zugriff darauf zu beschränken (siehe [Nur für Mitglieder: Zugangsbeschränkungen](membership-gates)), anstatt sich auf einen rabattierten Preis zu verlassen.

## Beispiel: Eine Handelsstufe mit Preislisten-Preisgestaltung

**Szenario:** Ihre "Trade"-Stufe erhält Großhandelspreise, die je nach Produkt variieren, nicht einen festen Prozentsatz.

1. Legen Sie auf der Trade-Stufe den **Preisgestaltungsmodus** auf **Preisliste pro Produkt** fest.
2. Gehen Sie zu **Mitgliedschaft > Mitgliedspreise** und fügen Sie eine Zeile hinzu: Stufe = `Trade`, Produkt = `Ceramic Planter — Large`, Mitgliedspreis = `18.00`.
3. Wiederholen Sie dies für jedes Produkt, das Sie im Großhandel anbieten möchten. Produkte, für die Sie keine Zeile hinzufügen, behalten ihren regulären Preis für Trade-Mitglieder.

## Beispiel: Eine VIP-Stufe mit einem festen Rabatt

**Szenario:** Ihre "VIP"-Stufe erhält 15 % Rabatt auf alles, ohne produktbezogene Einrichtung.

1.

Legen Sie auf der VIP-Stufe den **Preisgestaltungsmodus** auf **Prozentsatz vom regulären Preis** fest.
2.

Legen Sie den **Rabattprozentsatz** auf `15` fest.
3.

Jedes einfache, variable und digitale Produkt in Ihrem Katalog ist für VIP-Mitglieder nun 15 % günstiger, es sei denn, ein laufender Verkauf bietet bereits einen höheren Rabatt.

## Tipps

- Verwenden Sie eine Preisliste für eine kleine, kuratierte Auswahl von Produkten, die Sie aktiv verwalten (wie ein Großhandelskatalog); verwenden Sie einen Prozentsatz für einen breiten, store-weiten Vorteil, der leicht nachvollziehbar ist.
- Mit Mitgliedspreisen für Varianten können Sie beispielsweise die kleine Größe anders als die große Größe bepreisen – setzen Sie die Produktzebene als Fallback und fügen Sie Variantenzeilen nur hinzu, wenn der Preis tatsächlich abweicht.
- Denken Sie daran, dass Mitgliedspreise und laufende Verkäufe nicht kombinierbar sind – wenn Sie den erwarteten Mitgliedsrabatt nicht sehen, prüfen Sie, ob ein aktiver Verkaufspreis bereits niedriger ist.
- Testen Sie einen Mitgliedspreis, indem Sie sich als echtes Mitglied anmelden (oder dessen Identität übernehmen) und die Produktseite aufrufen – das ist der schnellste Weg, um sicherzustellen, dass eine Preislistenzeile korrekt verknüpft ist.
- Bundle-, Geschenkkarten-, anpassbare, konfigurierbare und Buchungsprodukte zeigen keinen Mitgliedspreis an – verschwenden Sie keine Zeit damit, einen Preislisteneintrag bei einem dieser Produkte zu debuggen; fügen Sie stattdessen ein Nur-für-Mitglieder-Gate hinzu, wenn Sie einschränken möchten, wer es kaufen kann.