import datetime
import os
from flask import Flask, jsonify, render_template, request, send_file

from calculator import ValidationError, calculate_credit
from exporter import build_workbook

app = Flask(__name__, static_folder="static", template_folder="templates")
app.config["JSON_AS_ASCII"] = False


def _parse_request_payload() -> dict:
    data = request.get_json(silent=True) or {}
    amount = float(data.get("amount", 0))
    months = int(data.get("months", 0))
    rate = float(data.get("rate", 0))
    payment_type = data.get("payment_type", "annuity")
    prepayments = data.get("prepayments", []) or []
    strategy = data.get("prepayment_strategy", "reduce_payment")
    installment = data.get("installment", False)

    if installment:
        rate = 0.0

    return {
        "amount": amount,
        "months": months,
        "rate": rate,
        "payment_type": payment_type,
        "prepayments": prepayments,
        "strategy": strategy,
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.post("/api/calc")
def api_calc():
    try:
        payload = _parse_request_payload()
        result = calculate_credit(
            amount=payload["amount"],
            months=payload["months"],
            rate=payload["rate"],
            payment_type=payload["payment_type"],
            prepayments=payload["prepayments"],
            strategy=payload["strategy"],
        )
        return jsonify(result)
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception:
        return jsonify({"error": "Ошибка расчета, проверьте данные."}), 500


@app.post("/api/export")
def api_export():
    try:
        payload = _parse_request_payload()
        result = calculate_credit(
            amount=payload["amount"],
            months=payload["months"],
            rate=payload["rate"],
            payment_type=payload["payment_type"],
            prepayments=payload["prepayments"],
            strategy=payload["strategy"],
        )
        buffer = build_workbook(result["summary"], result["schedule"])
        filename = f"credit_schedule_{datetime.date.today().isoformat()}.xlsx"
        return send_file(
            buffer,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True,
            download_name=filename,
        )
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception:
        return jsonify({"error": "Не удалось сформировать файл."}), 500


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=True)

