---
template_type: refund_notification
category: Core E-commerce
---

# Email Template: refund_notification

## Subject
返金が処理されました - 注文番号 #{{ order_number }}

## HTML Content
<mjml>
  <mj-body>
    <mj-section>
      <mj-column>
        <mj-text font-size="20px" font-weight="bold">
          返金が処理されました
        </mj-text>
        <mj-text>
          注文番号 #{{ order_number }} に対して返金が処理されました。
        </mj-text>
        <mj-text>
          <strong>返金額：</strong>{{ refund_amount }}
        </mj-text>
        {% if refund_parts %}
        <mj-text>
          <strong>返金先：</strong>{% for part in refund_parts %}<br />{{ part.method }}: {{ part.amount }}{% endfor %}
        </mj-text>
        {% endif %}
        {% if refund_days %}
        <mj-text>
          返金は {{ refund_days }} 個の営業日以内にあなたのアカウントに表示されます。
        </mj-text>
        {% endif %}
      </mj-column>
    </mj-section>
  </mj-body>
</mjml>

## Text Content
返金が処理されました

注文番号 #{{ order_number }} に対して返金が処理されました。

返金額：{{ refund_amount }}

{% if refund_parts %}返金先：
{% for part in refund_parts %}- {{ part.method }}: {{ part.amount }}
{% endfor %}
{% endif %}{% if refund_days %}返金は {{ refund_days }} 個の営業日以内にあなたのアカウントに表示されます。{% endif %}