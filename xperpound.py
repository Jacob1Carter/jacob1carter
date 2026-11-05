from flask import session, Blueprint, render_template, request, redirect, jsonify
import requests

xpp = Blueprint("xperpound", __name__)

def get_barcode_data(barcode):
    url = f"https://world.openfoodfacts.org/api/v2/product/{barcode}.json"
        
    headers = {
        "User-Agent": "Jacob1Carter/XperPound"
    }

    try:
        response = requests.get(url, headers=headers, timeout=15)

        response.raise_for_status()

        product = response.json()

        if product.get("status") == 1:
            return product

        print(jsonify({"error": "Product not found"}), 404)
        return None

    except requests.exceptions.RequestException as e:
        print(jsonify({"error": str(e)}), 500)
        return None

    except ValueError:
        print(jsonify({"error": "Invalid JSON response"}), 500)
        return None


@xpp.route("/")
def xpp_index():
    return render_template("xperpound/index.html")


@xpp.route("/result", methods=["POST"])
def xpp_result():
    barcode = request.form.get("barcode")
    vendor = request.form.get("vendor")
    
    data = get_barcode_data(barcode=barcode)

    if data is None:
        return "Product not found", 404
    
    brand = data["product"]["brands"]

    return render_template("xperpound/result.html", brand=brand)


def test():

    barcode = "5000112637922"

    url = f"https://world.openfoodfacts.org/api/v2/product/{barcode}.json"

    headers = {
        "User-Agent": "Jacob1Carter/XperPound"
    }

    try:
        response = requests.get(url, headers=headers, timeout=15)

        response.raise_for_status()

        product = response.json()

        if product.get("status") == 1:
            return product

        return None

    except requests.exceptions.RequestException as e:
        return jsonify({"error": str(e)}), 500

    except ValueError:
        return jsonify({"error": "Invalid JSON response"}), 500
