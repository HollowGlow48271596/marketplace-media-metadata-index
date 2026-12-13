import json
import sys

from media_index import InfraiClient, MarketplaceAsset, build_index


def main() -> None:
    image = sys.argv[1] if len(sys.argv) > 1 else "img_8f2c"
    asset = MarketplaceAsset("asset-104", "seller-22", image, "Buyer approved the crop", "order-9001")
    result = build_index(InfraiClient(), [asset], "marketplace-media")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
