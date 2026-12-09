---
template_type: refund_notification
category: Core E-commerce
---

# Email Template: refund_notification

## Subject
Remboursement traité - Commande n°{{ order_number }}

## HTML Content
<mjml>
  <mj-body>
    <mj-section>
      <mj-column>
        <mj-text font-size="20px" font-weight="bold">
          Remboursement traité
        </mj-text>
        <mj-text>
          Un remboursement a été traité pour la commande n°{{ order_number }}.
        </mj-text>
        <mj-text>
          <strong>Montant du remboursement :</strong> {{ refund_amount }}
        </mj-text>
        {% if refund_parts %}
        <mj-text>
          <strong>Remboursé sur :</strong>{% for part in refund_parts %}<br />{{ part.method }}: {{ part.amount }}{% endfor %}
        </mj-text>
        {% endif %}
        {% if refund_days %}
        <mj-text>
          Le remboursement apparaîtra sur votre compte dans {{ refund_days }} jours ouvrés.
        </mj-text>
        {% endif %}
      </mj-column>
    </mj-section>
  </mj-body>
</mjml>

## Text Content
Remboursement traité

Un remboursement a été traité pour la commande n°{{ order_number }}.

Montant du remboursement : {{ refund_amount }}

{% if refund_parts %}Remboursé sur :
{% for part in refund_parts %}- {{ part.method }}: {{ part.amount }}
{% endfor %}
{% endif %}{% if refund_days %}Le remboursement apparaîtra sur votre compte dans {{ refund_days }} jours ouvrés.{% endif %}