---
template_type: refund_notification
category: Core E-commerce
---

# Email Template: refund_notification

## Subject
退款已完成 - 訂單 #{{ order_number }}

## HTML Content
<mjml>
  <mj-body>
    <mj-section>
      <mj-column>
        <mj-text font-size="20px" font-weight="bold">
          退款已完成
        </mj-text>
        <mj-text>
          已為訂單 #{{ order_number }} 處理退款。
        </mj-text>
        <mj-text>
          <strong>退款金額：</strong>{{ refund_amount }}
        </mj-text>
        {% if refund_parts %}
        <mj-text>
          <strong>退款至：</strong>{% for part in refund_parts %}<br />{{ part.method }}: {{ part.amount }}{% endfor %}
        </mj-text>
        {% endif %}
        {% if refund_days %}
        <mj-text>
          退款將在 {{ refund_days }} 個營業日內顯示在您的帳戶中。
        </mj-text>
        {% endif %}
      </mj-column>
    </mj-section>
  </mj-body>
</mjml>

## Text Content
退款已完成

已為訂單 #{{ order_number }} 處理退款。

退款金額：{{ refund_amount }}

{% if refund_parts %}退款至：
{% for part in refund_parts %}- {{ part.method }}: {{ part.amount }}
{% endfor %}
{% endif %}{% if refund_days %}退款將在 {{ refund_days }} 個營業日內顯示在您的帳戶中。{% endif %}