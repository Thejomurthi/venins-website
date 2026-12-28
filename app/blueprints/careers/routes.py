import os
import uuid

import bleach
from flask import current_app, flash, redirect, render_template
from werkzeug.utils import secure_filename

from app.blueprints.careers import careers_bp
from app.extensions import db
from app.forms import ApplicationForm
from app.models import Job, JobApplication
from app.services.mail_service import NotificationDeliveryError, send_notification


@careers_bp.route("/careers")
def careers():
    jobs = Job.query.filter_by(status="open").all()
    return render_template("pages/careers.html", jobs=jobs)


@careers_bp.route("/careers/<slug>", methods=["GET", "POST"])
def career_detail(slug):
    job = Job.query.filter_by(slug=slug, status="open").first()
    if not job:
        return render_template("errors/404.html"), 404
    form = ApplicationForm()
    if form.validate_on_submit():
        name = bleach.clean(form.name.data.strip(), strip=True)
        email = bleach.clean(form.email.data.strip(), strip=True)
        phone = bleach.clean(form.phone.data.strip(), strip=True)
        experience = bleach.clean(form.experience.data.strip(), strip=True)
        note = bleach.clean((form.note.data or "").strip(), strip=True)
        resume = form.resume.data
        original_filename = secure_filename(resume.filename)
        extension = os.path.splitext(original_filename)[1].lower()
        filename = f"{uuid.uuid4().hex}{extension}"
        resume_data = resume.stream.read()
        resume.stream.seek(0)
        upload_dir = os.path.abspath(current_app.config["UPLOAD_FOLDER"])
        os.makedirs(upload_dir, exist_ok=True)
        resume.save(os.path.join(upload_dir, filename))
        application = JobApplication(
            job_id=job.id,
            name=name,
            email=email,
            phone=phone,
            resume_path=filename,
            note=note,
        )
        db.session.add(application)
        db.session.commit()
        body = (
            f"Role: {job.title}\n"
            f"Name: {name}\n"
            f"Email: {email}\n"
            f"Phone: {phone}\n"
            f"Experience: {experience}\n\n"
            f"Cover note:\n{note or 'Not provided'}"
        )
        try:
            send_notification(
                f"New VENINS PVT LTD application: {job.title}",
                body,
                current_app.config["SALES_EMAIL"],
                attachments=[(
                    original_filename,
                    resume.mimetype or "application/octet-stream",
                    resume_data,
                )],
            )
        except NotificationDeliveryError:
            flash(
                f"Your application was saved, but we couldn't email it. Please contact {current_app.config['SALES_EMAIL']}.",
                "error",
            )
        else:
            flash("Thank you. Your application has been received.", "success")
        return redirect(f"/careers/{slug}")
    return render_template("pages/career_detail.html", job=job, form=form)
