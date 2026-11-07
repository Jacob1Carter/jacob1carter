from flask import session, Blueprint, render_template, request, redirect, jsonify
import requests

API_KEY = "11a7787d-7090-452e-b030-bbb4f8138074"
DATASET_ID = "gd_mrul6fboecmswgvrj"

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


def scrape_asda(product_url):

    url = "https://api.brightdata.com/datasets/v3/scrape"

    params = {
        "dataset_id": DATASET_ID,
        "notify": "false",
        "include_errors": "true"
    }

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "input": [
            {
                "url": product_url,
                "all_variations": True
            }
        ]
    }

    response = requests.post(
        url,
        params=params,
        headers=headers,
        json=payload,
        timeout=90
    )

    response.raise_for_status()

    return response.json()


@xpp.route("/")
def xpp_index():
    return scrape_asda("https://www.asda.com/groceries/product/serveware-tableware/pink-white-bow-cereal-bowl/9305293")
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
