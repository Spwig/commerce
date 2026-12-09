---
template_type: refund_notification
category: Core E-commerce
---

# Email Template: refund_notification

## Subject
Refund Processed - Order #{{ order_number }}

## HTML Content
<mjml>
  <mj-body>
    <mj-section>
      <mj-column>
        <mj-text font-size="20px" font-weight="bold">
          Refund Processed
        </mj-text>
        <mj-text>
          A refund has been processed for order #{{ order_number }}.
        </mj-text>
        <mj-text>
          <strong>Refund Amount:</strong> {{ refund_amount }}
        </mj-text>
        {% if refund_parts %}
        <mj-text>
          <strong>Refunded to:</strong>{% for part in refund_parts %}<br />{{ part.method }}: {{ part.amount }}{% endfor %}
        </mj-text>
        {% endif %}
        {% if refund_days %}
        <mj-text>
          The refund will appear in your account within {{ refund_days }} business days.
        </mj-text>
        {% endif %}
      </mj-column>
    </mj-section>
  </mj-body>
</mjml>

## Text Content
Refund Processed

A refund has been processed for order #{{ order_number }}.

Refund Amount: {{ refund_amount }}

{% if refund_parts %}Refunded to:
{% for part in refund_parts %}- {{ part.method }}: {{ part.amount }}
{% endfor %}
{% endif %}{% if refund_days %}The refund will appear in your account within {{ refund_days }} business days.{% endif %}
