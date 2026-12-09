---
template_type: refund_notification
category: Core E-commerce
---

# Email Template: refund_notification

## Subject
Rimborso Processato - Ordine #{{ order_number }}

## HTML Content
<mjml>
  <mj-body>
    <mj-section>
      <mj-column>
        <mj-text font-size="20px" font-weight="bold">
          Rimborso Processato
        </mj-text>
        <mj-text>
          È stato processato un rimborso per l'ordine #{{ order_number }}.
        </mj-text>
        <mj-text>
          <strong>Importo del Rimborso:</strong> {{ refund_amount }}
        </mj-text>
        {% if refund_parts %}
        <mj-text>
          <strong>Rimborsato su:</strong>{% for part in refund_parts %}<br />{{ part.method }}: {{ part.amount }}{% endfor %}
        </mj-text>
        {% endif %}
        {% if refund_days %}
        <mj-text>
          L'importo del rimborso apparirà nel tuo account entro {{ refund_days }} giorni lavorativi.
        </mj-text>
        {% endif %}
      </mj-column>
    </mj-section>
  </mj-body>
</mjml>

## Text Content
Rimborso Processato

È stato processato un rimborso per l'ordine #{{ order_number }}.

Importo del Rimborso: {{ refund_amount }}

{% if refund_parts %}Rimborsato su:
{% for part in refund_parts %}- {{ part.method }}: {{ part.amount }}
{% endfor %}
{% endif %}{% if refund_days %}L'importo del rimborso apparirà nel tuo account entro {{ refund_days }} giorni lavorativi.{% endif %}