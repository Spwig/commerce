---
template_type: refund_notification
category: Core E-commerce
---

# Email Template: refund_notification

## Subject
Hoàn tiền đã được xử lý - Đơn hàng #{{ order_number }}

## HTML Content
<mjml>
  <mj-body>
    <mj-section>
      <mj-column>
        <mj-text font-size="20px" font-weight="bold">
          Hoàn tiền đã được xử lý
        </mj-text>
        <mj-text>
          Một khoản hoàn tiền đã được xử lý cho đơn hàng #{{ order_number }}.
        </mj-text>
        <mj-text>
          <strong>Số tiền hoàn lại:</strong> {{ refund_amount }}
        </mj-text>
        {% if refund_parts %}
        <mj-text>
          <strong>Hoàn tiền về:</strong>{% for part in refund_parts %}<br />{{ part.method }}: {{ part.amount }}{% endfor %}
        </mj-text>
        {% endif %}
        {% if refund_days %}
        <mj-text>
          Số tiền hoàn lại sẽ xuất hiện trong tài khoản của bạn trong vòng {{ refund_days }} ngày làm việc.
        </mj-text>
        {% endif %}
      </mj-column>
    </mj-section>
  </mj-body>
</mjml>

## Text Content
Hoàn tiền đã được xử lý

Một khoản hoàn tiền đã được xử lý cho đơn hàng #{{ order_number }}.

Số tiền hoàn lại: {{ refund_amount }}

{% if refund_parts %}Hoàn tiền về:
{% for part in refund_parts %}- {{ part.method }}: {{ part.amount }}
{% endfor %}
{% endif %}{% if refund_days %}Số tiền hoàn lại sẽ xuất hiện trong tài khoản của bạn trong vòng {{ refund_days }} ngày làm việc.{% endif %}