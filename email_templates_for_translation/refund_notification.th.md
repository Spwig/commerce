---
template_type: refund_notification
category: Core E-commerce
---

# Email Template: refund_notification

## Subject
ดำเนินการคืนเงินแล้ว - คำสั่งซื้อ #{{ order_number }}

## HTML Content
<mjml>
  <mj-body>
    <mj-section>
      <mj-column>
        <mj-text font-size="20px" font-weight="bold">
          ดำเนินการคืนเงินแล้ว
        </mj-text>
        <mj-text>
          ได้ดำเนินการคืนเงินสำหรับคำสั่งซื้อ #{{ order_number }} แล้ว
        </mj-text>
        <mj-text>
          <strong>จำนวนเงินคืน:</strong> {{ refund_amount }}
        </mj-text>
        {% if refund_parts %}
        <mj-text>
          <strong>คืนเงินไปที่:</strong>{% for part in refund_parts %}<br />{{ part.method }}: {{ part.amount }}{% endfor %}
        </mj-text>
        {% endif %}
        {% if refund_days %}
        <mj-text>
          จำนวนเงินคืนจะปรากฏในบัญชีของคุณภายใน {{ refund_days }} วันทำการ
        </mj-text>
        {% endif %}
      </mj-column>
    </mj-section>
  </mj-body>
</mjml>

## Text Content
ดำเนินการคืนเงินแล้ว

ได้ดำเนินการคืนเงินสำหรับคำสั่งซื้อ #{{ order_number }} แล้ว

จำนวนเงินคืน: {{ refund_amount }}

{% if refund_parts %}คืนเงินไปที่:
{% for part in refund_parts %}- {{ part.method }}: {{ part.amount }}
{% endfor %}
{% endif %}{% if refund_days %}จำนวนเงินคืนจะปรากฏในบัญชีของคุณภายใน {{ refund_days }} วันทำการ{% endif %}
