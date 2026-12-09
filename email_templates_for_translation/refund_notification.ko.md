---
template_type: refund_notification
category: Core E-commerce
---

# Email Template: refund_notification

## Subject
환불 완료 - 주문 #{{ order_number }}

## HTML Content
<mjml>
  <mj-body>
    <mj-section>
      <mj-column>
        <mj-text font-size="20px" font-weight="bold">
          환불 완료
        </mj-text>
        <mj-text>
          주문 #{{ order_number }}에 대한 환불이 처리되었습니다.
        </mj-text>
        <mj-text>
          <strong>환불 금액:</strong> {{ refund_amount }}
        </mj-text>
        {% if refund_parts %}
        <mj-text>
          <strong>환불 수단:</strong>{% for part in refund_parts %}<br />{{ part.method }}: {{ part.amount }}{% endfor %}
        </mj-text>
        {% endif %}
        {% if refund_days %}
        <mj-text>
          환불은 {{ refund_days }} 영업일 이내에 귀하의 계정에 나타날 예정입니다.
        </mj-text>
        {% endif %}
      </mj-column>
    </mj-section>
  </mj-body>
</mjml>

## Text Content
환불 완료

주문 #{{ order_number }}에 대한 환불이 처리되었습니다.

환불 금액: {{ refund_amount }}

{% if refund_parts %}환불 수단:
{% for part in refund_parts %}- {{ part.method }}: {{ part.amount }}
{% endfor %}
{% endif %}{% if refund_days %}환불은 {{ refund_days }} 영업일 이내에 귀하의 계정에 나타날 예정입니다.{% endif %}