"""
Online Quiz Maker Platform — Flask Backend
==========================================
Full-featured quiz platform with user auth, quiz creation,
quiz taking, scoring, leaderboard, and dashboard.
"""

from flask import (Flask, render_template, request, redirect, url_for,
                   session, flash, jsonify, abort)  # type: ignore
from flask_sqlalchemy import SQLAlchemy  # type: ignore
from werkzeug.security import generate_password_hash, check_password_hash  # type: ignore
from datetime import datetime, timezone
from functools import wraps
import os

# ---------------------------------------------------------------------------
# App Configuration
# ---------------------------------------------------------------------------
app = Flask(__name__)
app.secret_key = "quiz_secret_key_change_in_prod_2024"

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{os.path.join(BASE_DIR, 'quiz.db')}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# ---------------------------------------------------------------------------
# Database Models
# ---------------------------------------------------------------------------

class User(db.Model):
    """Registered user."""
    __tablename__ = "users"
    id            = db.Column(db.Integer, primary_key=True)
    username      = db.Column(db.String(80),  unique=True, nullable=False)
    email         = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at    = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    quizzes  = db.relationship("Quiz",    back_populates="creator",  lazy=True)
    attempts = db.relationship("Attempt", back_populates="user",     lazy=True)

    def set_password(self, pw):
        self.password_hash = generate_password_hash(pw)

    def check_password(self, pw):
        return check_password_hash(self.password_hash, pw)

    def __repr__(self):
        return f"<User {self.username}>"


class Quiz(db.Model):
    """A quiz created by a user."""
    __tablename__ = "quizzes"
    id          = db.Column(db.Integer, primary_key=True)
    title       = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default="")
    category    = db.Column(db.String(80),  default="General")
    time_limit  = db.Column(db.Integer, default=0)   # seconds; 0 = no limit
    creator_id  = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at  = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    creator   = db.relationship("User",     back_populates="quizzes")
    questions = db.relationship("Question", back_populates="quiz",    lazy=True,
                                cascade="all, delete-orphan")
    attempts  = db.relationship("Attempt",  back_populates="quiz",   lazy=True,
                                cascade="all, delete-orphan")

    @property
    def question_count(self):
        return len(self.questions)

    @property
    def attempt_count(self):
        return len(self.attempts)

    def __repr__(self):
        return f"<Quiz {self.title}>"


class Question(db.Model):
    """One question belonging to a quiz."""
    __tablename__ = "questions"
    id      = db.Column(db.Integer, primary_key=True)
    quiz_id = db.Column(db.Integer, db.ForeignKey("quizzes.id"), nullable=False)
    text    = db.Column(db.Text, nullable=False)
    opt_a   = db.Column(db.String(300), nullable=False)
    opt_b   = db.Column(db.String(300), nullable=False)
    opt_c   = db.Column(db.String(300), nullable=False)
    opt_d   = db.Column(db.String(300), nullable=False)
    correct = db.Column(db.String(1), nullable=False)  # 'a' | 'b' | 'c' | 'd'
    order   = db.Column(db.Integer, default=0)

    quiz    = db.relationship("Quiz",            back_populates="questions")
    answers = db.relationship("AttemptAnswer",   back_populates="question",
                              cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Question {self.id}: {self.text[:40]}>"


class Attempt(db.Model):
    """One user's attempt at a quiz."""
    __tablename__ = "attempts"
    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey("users.id"),   nullable=False)
    quiz_id     = db.Column(db.Integer, db.ForeignKey("quizzes.id"), nullable=False)
    score       = db.Column(db.Integer, default=0)
    total       = db.Column(db.Integer, default=0)
    started_at  = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    finished_at = db.Column(db.DateTime, nullable=True)

    user    = db.relationship("User",         back_populates="attempts")
    quiz    = db.relationship("Quiz",         back_populates="attempts")
    answers = db.relationship("AttemptAnswer", back_populates="attempt",
                              cascade="all, delete-orphan", lazy=True)

    @property
    def percentage(self):
        return round((self.score / self.total * 100), 1) if self.total else 0


class AttemptAnswer(db.Model):
    """The answer a user gave for one question in an attempt."""
    __tablename__ = "attempt_answers"
    id          = db.Column(db.Integer, primary_key=True)
    attempt_id  = db.Column(db.Integer, db.ForeignKey("attempts.id"),   nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey("questions.id"),  nullable=False)
    chosen      = db.Column(db.String(1), nullable=True)  # None = skipped

    attempt  = db.relationship("Attempt",  back_populates="answers")
    question = db.relationship("Question", back_populates="answers")

    @property
    def is_correct(self):
        return self.chosen == self.question.correct


# ---------------------------------------------------------------------------
# Helpers / Decorators
# ---------------------------------------------------------------------------

def login_required(f):
    """Redirect to login if user is not in session."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def current_user():
    """Return the logged-in User object or None."""
    uid = session.get("user_id")
    return User.query.get(uid) if uid else None


CATEGORIES = [
    "General", "Mathematics", "Science", "History",
    "Geography", "Technology", "Sports", "Arts",
    "Literature", "Language", "Other"
]

# ---------------------------------------------------------------------------
# Context Processor — inject user into every template
# ---------------------------------------------------------------------------

@app.context_processor
def inject_user():
    return dict(current_user=current_user(), categories=CATEGORIES)


# ---------------------------------------------------------------------------
# Home
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    recent_quizzes = Quiz.query.order_by(Quiz.created_at.desc()).limit(6).all()
    total_quizzes  = Quiz.query.count()
    total_users    = User.query.count()
    total_attempts = Attempt.query.count()
    return render_template("index.html",
                           recent_quizzes=recent_quizzes,
                           total_quizzes=total_quizzes,
                           total_users=total_users,
                           total_attempts=total_attempts)


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email    = request.form.get("email",    "").strip().lower()
        password = request.form.get("password", "")
        confirm  = request.form.get("confirm",  "")

        # Validation
        if not all([username, email, password, confirm]):
            flash("All fields are required.", "danger")
        elif password != confirm:
            flash("Passwords do not match.", "danger")
        elif len(password) < 6:
            flash("Password must be at least 6 characters.", "danger")
        elif User.query.filter_by(username=username).first():
            flash("Username already taken.", "danger")
        elif User.query.filter_by(email=email).first():
            flash("Email already registered.", "danger")
        else:
            user = User()
            user.username = username
            user.email = email
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            session["user_id"] = user.id
            flash(f"Welcome, {username}! Your account has been created.", "success")
            return redirect(url_for("dashboard"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        identifier = request.form.get("identifier", "").strip()
        password   = request.form.get("password",   "")
        # Allow login with username OR email
        user = (User.query.filter_by(username=identifier).first() or
                User.query.filter_by(email=identifier.lower()).first())
        if user and user.check_password(password):
            session["user_id"] = user.id
            flash(f"Welcome back, {user.username}!", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid credentials. Please try again.", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

@app.route("/dashboard")
@login_required
def dashboard():
    user_id = session["user_id"]
    my_quizzes = Quiz.query.filter_by(creator_id=user_id)\
                           .order_by(Quiz.created_at.desc()).all()
    my_attempts = Attempt.query.filter_by(user_id=user_id)\
                               .order_by(Attempt.finished_at.desc()).all()
    return render_template("dashboard.html",
                           my_quizzes=my_quizzes,
                           my_attempts=my_attempts)


# ---------------------------------------------------------------------------
# Quiz List / Browse
# ---------------------------------------------------------------------------

@app.route("/quizzes")
def quiz_list():
    search   = request.args.get("q",        "").strip()
    category = request.args.get("category", "")
    sort     = request.args.get("sort",     "newest")

    q = Quiz.query
    if search:
        q = q.filter(Quiz.title.ilike(f"%{search}%"))
    if category:
        q = q.filter_by(category=category)
    if sort == "popular":
        # Subquery: count attempts per quiz — simple approach
        quizzes = sorted(q.all(), key=lambda qz: qz.attempt_count, reverse=True)
    else:
        quizzes = q.order_by(Quiz.created_at.desc()).all()

    return render_template("quiz_list.html",
                           quizzes=quizzes,
                           search=search,
                           selected_category=category,
                           sort=sort)


# API: AJAX search
@app.route("/api/quizzes")
def api_quizzes():
    search   = request.args.get("q",        "").strip()
    category = request.args.get("category", "")
    q = Quiz.query
    if search:
        q = q.filter(Quiz.title.ilike(f"%{search}%"))
    if category:
        q = q.filter_by(category=category)
    quizzes = q.order_by(Quiz.created_at.desc()).limit(20).all()
    return jsonify([{
        "id":        qz.id,
        "title":     qz.title,
        "category":  qz.category,
        "questions": qz.question_count,
        "creator":   qz.creator.username,
        "attempts":  qz.attempt_count,
    } for qz in quizzes])


# ---------------------------------------------------------------------------
# Quiz Create
# ---------------------------------------------------------------------------

@app.route("/quiz/create", methods=["GET", "POST"])
@login_required
def quiz_create():
    if request.method == "POST":
        title       = request.form.get("title",       "").strip()
        description = request.form.get("description", "").strip()
        category    = request.form.get("category",    "General")
        time_limit  = int(request.form.get("time_limit", 0) or 0)

        if not title:
            flash("Quiz title is required.", "danger")
            return redirect(url_for("quiz_create"))

        user_id = session["user_id"]
        quiz = Quiz()
        quiz.title = title
        quiz.description = description
        quiz.category = category
        quiz.time_limit = time_limit
        quiz.creator_id = user_id
        db.session.add(quiz)
        db.session.flush()  # get quiz.id before commit

        # Parse dynamic questions
        texts = request.form.getlist("q_text[]")
        for idx, text in enumerate(texts):
            text = text.strip()
            if not text:
                continue
            q = Question()
            q.quiz_id = quiz.id
            q.text    = text
            q.opt_a   = request.form.getlist("q_a[]")[idx]
            q.opt_b   = request.form.getlist("q_b[]")[idx]
            q.opt_c   = request.form.getlist("q_c[]")[idx]
            q.opt_d   = request.form.getlist("q_d[]")[idx]
            q.correct = request.form.getlist("q_correct[]")[idx]
            q.order   = idx
            db.session.add(q)

        db.session.commit()
        flash("Quiz created successfully! 🎉", "success")
        return redirect(url_for("quiz_list"))

    return render_template("quiz_create.html")


# ---------------------------------------------------------------------------
# Quiz Edit
# ---------------------------------------------------------------------------

@app.route("/quiz/<int:qid>/edit", methods=["GET", "POST"])
@login_required
def quiz_edit(qid):
    quiz = Quiz.query.get_or_404(qid)
    user_id = session["user_id"]
    if quiz.creator_id != user_id:
        abort(403)

    if request.method == "POST":
        quiz.title       = request.form.get("title",       "").strip() or quiz.title
        quiz.description = request.form.get("description", "").strip()
        quiz.category    = request.form.get("category",    "General")
        quiz.time_limit  = int(request.form.get("time_limit", 0) or 0)

        # Remove old questions and re-add
        for q in quiz.questions:
            db.session.delete(q)
        db.session.flush()

        texts = request.form.getlist("q_text[]")
        for idx, text in enumerate(texts):
            text = text.strip()
            if not text:
                continue
            q = Question()
            q.quiz_id = quiz.id
            q.text    = text
            q.opt_a   = request.form.getlist("q_a[]")[idx]
            q.opt_b   = request.form.getlist("q_b[]")[idx]
            q.opt_c   = request.form.getlist("q_c[]")[idx]
            q.opt_d   = request.form.getlist("q_d[]")[idx]
            q.correct = request.form.getlist("q_correct[]")[idx]
            q.order   = idx
            db.session.add(q)

        db.session.commit()
        flash("Quiz updated successfully! ✅", "success")
        return redirect(url_for("dashboard"))

    return render_template("quiz_edit.html", quiz=quiz)


# ---------------------------------------------------------------------------
# Quiz Delete
# ---------------------------------------------------------------------------

@app.route("/quiz/<int:qid>/delete", methods=["POST"])
@login_required
def quiz_delete(qid):
    quiz = Quiz.query.get_or_404(qid)
    user_id = session["user_id"]
    if quiz.creator_id != user_id:
        abort(403)
    db.session.delete(quiz)
    db.session.commit()
    flash("Quiz deleted.", "info")
    return redirect(url_for("dashboard"))


# ---------------------------------------------------------------------------
# Take Quiz
# ---------------------------------------------------------------------------

@app.route("/quiz/<int:qid>/take")
@login_required
def quiz_take(qid):
    quiz = Quiz.query.get_or_404(qid)
    if not quiz.questions:
        flash("This quiz has no questions yet.", "warning")
        return redirect(url_for("quiz_list"))
    questions = sorted(quiz.questions, key=lambda q: q.order)
    return render_template("quiz_take.html", quiz=quiz, questions=questions)


@app.route("/quiz/<int:qid>/submit", methods=["POST"])
@login_required
def quiz_submit(qid):
    quiz      = Quiz.query.get_or_404(qid)
    questions = sorted(quiz.questions, key=lambda q: q.order)

    user_id = session["user_id"]
    attempt = Attempt()
    attempt.user_id = user_id
    attempt.quiz_id = quiz.id
    attempt.total = len(questions)
    db.session.add(attempt)
    db.session.flush()

    _score: int = sum(1 for q in questions if request.form.get(f"q_{q.id}", "") == q.correct)
    for q in questions:
        chosen     = request.form.get(f"q_{q.id}", "")
        ans = AttemptAnswer()
        ans.attempt_id = attempt.id
        ans.question_id = q.id
        ans.chosen = chosen or None
        db.session.add(ans)

    attempt.score       = _score
    attempt.finished_at = datetime.now(timezone.utc)
    db.session.commit()
    return redirect(url_for("quiz_results", aid=attempt.id))


# ---------------------------------------------------------------------------
# Results
# ---------------------------------------------------------------------------

@app.route("/attempt/<int:aid>/results")
@login_required
def quiz_results(aid):
    attempt   = Attempt.query.get_or_404(aid)
    user_id = session["user_id"]
    if attempt.user_id != user_id:
        abort(403)
    questions = sorted(attempt.quiz.questions, key=lambda q: q.order)
    # Build answer map {question_id: AttemptAnswer}
    ans_map = {a.question_id: a for a in attempt.answers}
    return render_template("quiz_results.html",
                           attempt=attempt,
                           questions=questions,
                           ans_map=ans_map)


# ---------------------------------------------------------------------------
# Leaderboard
# ---------------------------------------------------------------------------

@app.route("/quiz/<int:qid>/leaderboard")
def leaderboard(qid):
    quiz = Quiz.query.get_or_404(qid)
    # Best attempt per user (highest score, then fastest time)
    all_attempts = (Attempt.query
                    .filter_by(quiz_id=qid)
                    .filter(Attempt.finished_at.isnot(None))
                    .order_by(Attempt.score.desc(), Attempt.finished_at)
                    .all())
    # Deduplicate: keep best attempt per user
    seen    = set()
    leaders = []
    for a in all_attempts:
        if a.user_id not in seen:
            seen.add(a.user_id)
            leaders.append(a)
        if len(leaders) >= 10:
            break
    return render_template("leaderboard.html", quiz=quiz, leaders=leaders)


# API: leaderboard JSON
@app.route("/api/leaderboard/<int:qid>")
def api_leaderboard(qid):
    quiz     = Quiz.query.get_or_404(qid)
    attempts = (Attempt.query.filter_by(quiz_id=qid)
                .filter(Attempt.finished_at.isnot(None))
                .order_by(Attempt.score.desc()).limit(10).all())
    return jsonify([{
        "rank":       idx + 1,
        "username":   a.user.username,
        "score":      a.score,
        "total":      a.total,
        "percentage": a.percentage,
    } for idx, a in enumerate(attempts)])


# ---------------------------------------------------------------------------
# Error Handlers
# ---------------------------------------------------------------------------

@app.errorhandler(403)
def forbidden(e):
    return render_template("error.html", code=403, msg="Forbidden — you don't have access."), 403

@app.errorhandler(404)
def not_found(e):
    return render_template("error.html", code=404, msg="Page not found."), 404


# ---------------------------------------------------------------------------
# DB Init & Run
# ---------------------------------------------------------------------------

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=True, port=5000)
