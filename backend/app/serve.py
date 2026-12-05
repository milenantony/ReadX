import logging
import os

import uvicorn

def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    uvicorn.run(
        "app.main:app",
        host=os.getenv("READX_BIND_HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8000")),
        proxy_headers=True,
        forwarded_allow_ips=os.getenv("FORWARDED_ALLOW_IPS", "127.0.0.1"),
        access_log=False,
        server_header=False,
        ssl_certfile=os.getenv("READX_TLS_CERT") or None,
        ssl_keyfile=os.getenv("READX_TLS_KEY") or None,
    )

if __name__ == "__main__":
    main()
