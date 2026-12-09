---
template_type: refund_notification
category: Core E-commerce
---

# Email Template: refund_notification

## Subject
Возврат обработан - Заказ #{{ order_number }}

## HTML Content
<mjml>
  <mj-body>
    <mj-section>
      <mj-column>
        <mj-text font-size="20px" font-weight="bold">
          Возврат обработан
        </mj-text>
        <mj-text>
          Возврат был обработан для заказа #{{ order_number }}.
        </mj-text>
        <mj-text>
          <strong>Сумма возврата:</strong> {{ refund_amount }}
        </mj-text>
        {% if refund_parts %}
        <mj-text>
          <strong>Возвращено на:</strong>{% for part in refund_parts %}<br />{{ part.method }}: {{ part.amount }}{% endfor %}
        </mj-text>
        {% endif %}
        {% if refund_days %}
        <mj-text>
          Возврат появится на вашем счете в течение {{ refund_days }} рабочих дней.
        </mj-text>
        {% endif %}
      </mj-column>
    </mj-section>
  </mj-body>
</mjml>

## Text Content
Возврат обработан

Возврат был обработан для заказа #{{ order_number }}.

Сумма возврата: {{ refund_amount }}

{% if refund_parts %}Возвращено на:
{% for part in refund_parts %}- {{ part.method }}: {{ part.amount }}
{% endfor %}
{% endif %}{% if refund_days %}Возврат появится на вашем счете в течение {{ refund_days }} рабочих дней.{% endif %}