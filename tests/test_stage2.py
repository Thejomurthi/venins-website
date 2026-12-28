from io import BytesIO

from app import create_app
from app.extensions import db
from app.models import Category, Post


def test_home_page_renders():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    client = app.test_client()
    response = client.get("/")
    assert response.status_code == 200
    assert b"VENINS PVT LTD" in response.data
    assert b"We Build What the" in response.data
    assert b"Future Runs On." in response.data
    assert b"What we do" in response.data
    assert b"Who we are" in response.data
    assert b"How we deliver" in response.data
    assert b"https://whatsapp.com/channel/0029Vb7L6GHC6Zvs4S57b532" in response.data
    assert b"https://www.instagram.com/venins_solutions?dmpr=MWptbHY5ZTlpZG10Mw==" in response.data
    assert b"https://www.linkedin.com/in/venins-solutions-369006459" in response.data
    assert b"SYSTEMS MAP" not in response.data
    assert b"img/venins-pvt-ltd-logo.jpg" in response.data
    assert b"img/venins-pvt-ltd-icon-512.png" in response.data
    assert b"favicon.ico" in response.data
    assert b"video/hero-laptop-work.mp4" in response.data
    assert b"lp-about-photo" in response.data
    assert b"lp-process-photo" in response.data
    assert b"lp-ai-photo" in response.data
    assert b"Tiptur, Tumakuru, Karnataka 572201" in response.data
    assert b"bi-geo-alt-fill" in response.data
    assert b"lp-tech-row" not in response.data
    service_titles = (
        b"Web Application Development",
        b"App Development",
        b"Digital Marketing",
        b"Data Analytics",
        b"Database Administration",
    )
    service_positions = [response.data.index(title) for title in service_titles]
    assert service_positions == sorted(service_positions)
    for path in (
        "/static/favicon.ico",
        "/static/img/venins-pvt-ltd-icon-512.png",
        "/static/img/venins-pvt-ltd-logo.jpg",
        "/static/img/hero-wave.svg",
        "/static/img/editorial/service-web.jpg",
        "/static/img/editorial/service-mobile.jpg",
        "/static/img/editorial/service-marketing.jpg",
        "/static/img/editorial/service-data.jpg",
        "/static/img/editorial/service-database.jpg",
        "/static/img/editorial/service-ai.jpg",
        "/static/img/editorial/service-consulting.jpg",
        "/static/img/editorial/team-collaboration.jpg",
        "/static/video/hero-laptop-work.mp4",
        "/static/video/industry-office-work.mp4",
        "/static/video/about-team-collaboration.mp4",
        "/static/video/insights-data-review.mp4",
    ):
        assert client.get(path).status_code == 200


def test_core_content_routes_render():
    app = create_app("testing")
    client = app.test_client()
    for path in (
        "/services",
        "/services/data-analytics",
        "/services/dba",
        "/services/web-development",
        "/services/ai-solutions",
        "/services/it-solutions",
        "/services/app-development",
        "/services/digital-marketing",
        "/industries",
        "/about",
    ):
        response = client.get(path)
        assert response.status_code == 200

    services = client.get("/services").data
    assert b"page-hero--video" in services
    assert b"video/hero-laptop-work.mp4" in services
    assert b"partnership-photo" in services
    for image_name in (
        b"service-web.jpg",
        b"service-mobile.jpg",
        b"service-marketing.jpg",
        b"service-data.jpg",
        b"service-database.jpg",
        b"service-ai.jpg",
        b"service-consulting.jpg",
    ):
        assert image_name in services
    requested_order = (
        b"Web Application Development",
        b"App Development",
        b"Digital Marketing",
        b"Data Analytics",
        b"Database Administration",
    )
    positions = [services.index(name) for name in requested_order]
    assert positions == sorted(positions)

    industries = client.get("/industries").data
    assert b"page-hero--video" in industries
    assert b"video/industry-office-work.mp4" in industries
    assert b"industry-detail-photo" in industries

    about = client.get("/about").data
    assert b"video/about-team-collaboration.mp4" in about
    assert b"about-story-visual" in about
    assert b"about-principles-art" not in about

    service_detail = client.get("/services/data-analytics").data
    assert b"page-hero--video" in service_detail
    assert b"video/hero-laptop-work.mp4" in service_detail

    assert b"video/industry-office-work.mp4" in industries


def test_insight_cards_show_category_images():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        category = Category(name="AI")
        db.session.add(
            Post(
                slug="responsible-ai",
                title="Responsible AI in practice",
                excerpt="A practical overview of responsible AI.",
                body="Article content.",
                status="published",
                category=category,
            )
        )
        db.session.commit()

    response = app.test_client().get("/insights")
    assert response.status_code == 200
    assert b"insight-card-photo" in response.data
    assert b"img/editorial/service-ai.jpg" in response.data


def test_contact_quote_and_careers_routes_render():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    client = app.test_client()
    for path in ("/contact", "/quote", "/careers"):
        response = client.get(path)
        assert response.status_code == 200


def test_contact_enquiry_notifies_configured_sales_email(monkeypatch):
    app = create_app("testing")
    app.config["SALES_EMAIL"] = "veninspvtltd@gmail.com"
    with app.app_context():
        db.create_all()

    sent = []
    monkeypatch.setattr(
        "app.blueprints.contact.routes.send_notification",
        lambda subject, body, recipient: sent.append((subject, body, recipient)),
    )
    response = app.test_client().post(
        "/contact",
        data={
            "name": "Test Client",
            "email": "client@example.com",
            "phone": "+1234567890",
            "service": "app-development",
            "message": "Please contact me about app development services.",
            "consent": "y",
        },
    )

    assert response.status_code == 302
    assert len(sent) == 1
    assert sent[0][2] == "veninspvtltd@gmail.com"
    assert "Service: app-development" in sent[0][1]


def test_seeded_career_roles_accept_and_email_applications(monkeypatch, tmp_path):
    app = create_app("testing")
    app.config["SALES_EMAIL"] = "veninspvtltd@gmail.com"
    app.config["UPLOAD_FOLDER"] = str(tmp_path)
    with app.app_context():
        db.create_all()

    seed_result = app.test_cli_runner().invoke(args=["seed"])
    assert seed_result.exit_code == 0

    client = app.test_client()
    openings = client.get("/careers")
    assert b"Software Developer" in openings.data
    assert b"Software Tester / QA Engineer" in openings.data
    detail = client.get("/careers/software-developer")
    assert detail.status_code == 200
    assert b"Apply for this role" in detail.data

    sent = []
    monkeypatch.setattr(
        "app.blueprints.careers.routes.send_notification",
        lambda subject, body, recipient, attachments=(): sent.append(
            (subject, body, recipient, attachments)
        ),
    )
    response = client.post(
        "/careers/software-developer",
        data={
            "name": "Test Applicant",
            "email": "applicant@example.com",
            "phone": "+1234567890",
            "experience": "3 years",
            "note": "Interested in the role.",
            "resume": (BytesIO(b"%PDF-1.4 test resume"), "resume.pdf"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Your application has been received." in response.data
    assert len(sent) == 1
    assert sent[0][2] == "veninspvtltd@gmail.com"
    assert "Role: Software Developer" in sent[0][1]
    assert "Email: applicant@example.com" in sent[0][1]
    assert sent[0][3][0][0] == "resume.pdf"
    assert sent[0][3][0][2] == b"%PDF-1.4 test resume"


def test_insights_search_and_legal_routes_render():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    client = app.test_client()
    for path in ("/insights", "/search?q=data", "/privacy", "/terms", "/responsible-ai", "/robots.txt", "/sitemap.xml"):
        response = client.get(path)
        assert response.status_code == 200
        if path == "/insights":
            assert b"video/insights-data-review.mp4" in response.data


def test_admin_login_and_protection():
    app = create_app("testing")
    client = app.test_client()
    response = client.get("/admin/")
    assert response.status_code == 302
    assert "/admin/login" in response.headers["Location"]
    response = client.get("/admin/login")
    assert response.status_code == 200


def test_ai_chat_graceful_fallback():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    client = app.test_client()
    response = client.post("/api/chat", json={"message": "Tell me about AI solutions"})
    assert response.status_code == 200
    assert b"AI Solutions" in response.data
