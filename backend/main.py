"""
Crystal Ball — 应用入口

Flask 应用工厂 + 启动脚本。
精简版：Excel → 图谱 → 仿真 → 报告
"""

import os

from flask import Flask
from flask_cors import CORS

from .settings import settings
from .utils.logger import setup_logger, get_logger


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = settings.max_upload_mb * 1024 * 1024

    if hasattr(app, "json") and hasattr(app.json, "ensure_ascii"):
        app.json.ensure_ascii = False

    logger = setup_logger("crystal_ball")

    is_reloader = os.environ.get("WERKZEUG_RUN_MAIN") == "true"
    should_log = not settings.debug or is_reloader

    if should_log:
        logger.info("=" * 50)
        logger.info("Crystal Ball Backend 启动中...")
        logger.info("=" * 50)

    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # 5 个蓝图：数据源、业务画像、仿真运行、报告、配置
    from .api.v1.datasources import datasources_bp
    from .api.v1.profiles import profiles_bp
    from .api.v1.runs import runs_bp
    from .api.v1.reports import reports_bp
    from .api.v1.config import config_bp

    app.register_blueprint(datasources_bp, url_prefix="/api/v1/datasources")
    app.register_blueprint(profiles_bp, url_prefix="/api/v1/profiles")
    app.register_blueprint(runs_bp, url_prefix="/api/v1/runs")
    app.register_blueprint(reports_bp, url_prefix="/api/v1/reports")
    app.register_blueprint(config_bp, url_prefix="/api/v1/config")

    @app.route("/health")
    def health():
        return {"status": "ok", "service": "Crystal Ball"}

    if should_log:
        logger.info("Crystal Ball Backend 启动完成")

    return app


def main():
    app = create_app()
    app.run(
        host=settings.host,
        port=settings.port,
        debug=settings.debug,
        threaded=True,
    )


if __name__ == "__main__":
    main()
