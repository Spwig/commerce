---
title: Genehmigen von Mitgliedschaftsanfragen
---

Bestimmte Ebenen funktionieren am besten, wenn Sie auswählen, wer Zugang erhält: ein Handelsprogramm für verifizierte Unternehmen, ein Gründerclub oder ein Mitgliederbereich, den Sie selektiv halten möchten. Markieren Sie eine Ebene als **Genehmigung zum Beitreten erforderlich**, und Kunden beantragen den Zugang, anstatt sofort beizutreten. Sie prüfen dann jede Anfrage.

## Aktivieren der Genehmigung für eine Ebene

![Abschnitt Beitritt und Einladungen im Ebenenformular](/static/core/admin/img/help/membership-tiers/membership-tier-form.webp)

1. Gehen Sie zu **Mitgliedschaft > Ebenen** und öffnen Sie die Ebene (oder fügen Sie eine neue hinzu).
2. Aktivieren Sie im Abschnitt **Beitritt & Einladungen** die Option **Genehmigung zum Beitreten erforderlich**.
3. Klicken Sie auf **Speichern**.

So treten Kunden jeder Art von Ebene bei:

| Ebenenkonfiguration | Was der Kunde unter Meine Mitgliedschaft sieht |
|---|---|
| Kostenlos, keine Genehmigung | **Kostenlos beitreten**, wodurch er sofort Mitglied wird |
| Kostenlos, **Genehmigung zum Beitreten erforderlich** | **Zugang anfragen**, was in Ihre Warteschlange geht |
| Bezahlbar | **Abonnieren**, was ihn zur Abrechnung für das Abo führt |

> **Hinweis:** Bezahlbaren Ebenen wird beigetreten, indem man ein Abo abschließt, daher betrifft **Genehmigung zum Beitreten erforderlich** nur kostenlose Ebenen. Ebenen, die nicht aktiviert sind, werden Kunden nicht angezeigt.

## Was Kunden tun

Unter **Konto > Meine Mitgliedschaft** klickt der Kunde auf **Zugang anfragen** bei der Ebene. Der Button ändert sich dann in ein **Anfrage ausstehend**-Badge, und er kann keine zweite Anfrage für dieselbe Ebene stellen, während die erste aussteht. Er ist kein Mitglied und erhält keine Mitgliedspreise oder -zugänge, bis Sie genehmigen.

## Prüfen von Anfragen

![Anfragen-Warteschlange](/static/core/admin/img/help/membership-requests/requests-queue.webp)

Öffnen Sie **Mitgliedschaft > Anfragen**. Jede Zeile zeigt den Kunden, die Ebene, den Status (**Ausstehend**, **Genehmigt** oder **Abgelehnt**), wann sie gestellt wurde und wer sie geprüft hat. Filtern Sie nach **Status**, um nur **Ausstehende** Anfragen zu sehen, oder nach Ebene, wenn Sie mehrere betreiben. Sie können nach dem Benutzernamen oder der E-Mail-Adresse des Kunden suchen.

1. Markieren Sie die Anfragen, über die Sie entscheiden möchten.
2. Wählen Sie eine Aktion aus dem Dropdown-Menü **Aktion**:
   - **Ausgewählte Anfragen genehmigen (verlieh Mitgliedschaft)** macht jeden Kunden zum Mitglied der Ebene und informiert ihn per E-Mail darüber.
   - **Ausgewählte Anfragen ablehnen** lehnt sie ab und sendet dem Kunden eine Ablehnungsbenachrichtigung per E-Mail.
3. Klicken Sie auf **Los**. Eine Nachricht teilt Ihnen mit, wie viele Anfragen genehmigt oder abgelehnt wurden.

Nur **Ausstehende** Anfragen werden verarbeitet. Wenn Sie eine Anfrage auswählen, die bereits entschieden wurde, bleibt sie unverändert, sodass zwei gleichzeitig prüfende Mitarbeiter nichts doppelt verarbeiten. Die Spalten **Geprüft von** und **Geprüft am** erfassen, wer entschieden hat und wann.

> **Hinweis:** Sie benötigen Berechtigung, um Mitgliedschaften zu ändern, um zu genehmigen oder abzulehnen. Wenn Sie die Aktionen nicht sehen, bitten Sie den Shopbesitzer, Ihrer Rolle Zugriff unter **Mitarbeiterrollen > Mitgliedschaft** zu geben (siehe [Mitarbeiterrollen](staff-roles)).

## Anfragen, die von Einladungen stammen

Wenn ein Mitglied einen Freund in eine Ebene einlädt, für die eine Genehmigung erforderlich ist (oder wenn **Mitglieder-Einladungen erfordern Genehmigung** aktiviert ist), landet die Annahme des Freundes ebenfalls in dieser Warteschlange als ausstehende Anfrage. Der Hinweis darauf lautet "Hat eine Mitglieder-Einladung angenommen." Genehmigen Sie es auf genau dieselbe Weise. Siehe [Personen zu einer Mitgliedschaftsebene einladen](membership-invitations).

## Tipps

- Prüfen Sie die Warteschlange regelmäßig. Kunden sehen nur ein **Anfrage ausstehend**-Badge, bis Sie entscheiden, daher sorgt eine schnelle Bearbeitung für einen guten ersten Eindruck. Der Eintrag **Anfragen** in der Seitenleiste **Mitgliedschaft** führt Sie direkt dorthin.
- Filtern Sie die Liste zuerst auf **Ausstehend**, wählen Sie dann alle aus und prüfen Sie den Rest auf einen Blick.

- Ablehnen blockiert den Kunden nicht dauerhaft. Er kann danach erneut **Zugang anfragen** sehen und erneut anfragen, daher lassen Sie ihn separat wissen, wenn es einen Grund gibt, warum er nicht sollte.
- Wenn Sie eine bestimmte Person ohne Anfrage hereinlassen möchten, verwenden Sie **In Mitglied umwandeln** in der Kundenliste (siehe [Kunden in Mitglieder umwandeln](managing-members)) oder senden Sie eine [Einladung](membership-invitations).
- Genehmigungen und Ablehnungen werden im Admin-Audit-Log aufgezeichnet.