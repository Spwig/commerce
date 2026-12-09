---
template_type: refund_notification
category: Core E-commerce
---

# Email Template: refund_notification

## Subject
İade İşlemi Yapıldı - Sipariş #{{ order_number }}

## HTML Content
<mjml>
  <mj-body>
    <mj-section>
      <mj-column>
        <mj-text font-size="20px" font-weight="bold">
          İade İşlemi Yapıldı
        </mj-text>
        <mj-text>
          Sipariş #{{ order_number }} için bir iade işlemi yapıldı.
        </mj-text>
        <mj-text>
          <strong>İade Tutarı:</strong> {{ refund_amount }}
        </mj-text>
        {% if refund_parts %}
        <mj-text>
          <strong>İade edildiği yer:</strong>{% for part in refund_parts %}<br />{{ part.method }}: {{ part.amount }}{% endfor %}
        </mj-text>
        {% endif %}
        {% if refund_days %}
        <mj-text>
          İade, hesabınıza {{ refund_days }} iş günü içinde yansıtılacaktır.
        </mj-text>
        {% endif %}
      </mj-column>
    </mj-section>
  </mj-body>
</mjml>

## Text Content
İade İşlemi Yapıldı

Sipariş #{{ order_number }} için bir iade işlemi yapıldı.

İade Tutarı: {{ refund_amount }}

{% if refund_parts %}İade edildiği yer:
{% for part in refund_parts %}- {{ part.method }}: {{ part.amount }}
{% endfor %}
{% endif %}{% if refund_days %}İade, hesabınıza {{ refund_days }} iş günü içinde yansıtılacaktır.{% endif %}