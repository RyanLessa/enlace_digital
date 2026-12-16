"""Popula o banco de desenvolvimento com escolas, usuários e avaliações fictícias.

Uso (na raiz do projeto, depois de `alembic upgrade head`):
    python -m enlace_digital.helpers.seed_mock --limpar
"""

import argparse
import csv
import random
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from enlace_digital.helpers.import_schools import import_schools
from enlace_digital.interface.models import (
    Group,
    Neighborhood,
    Review,
    ReviewGroupScore,
    School,
    SchoolGroupScore,
    User,
)
from enlace_digital.interface.repositories import (
    ReviewRepository,
    SchoolRepository,
    UserRepository,
)
from enlace_digital.settings.get_db import SessionLocal, engine
from enlace_digital.use_cases.services.security import hash_password

EMAIL_DOMAIN = "mock.example.com"
DEFAULT_PASSWORD = "Enlace@2026"

FIRST_NAMES = [
    "Ana", "Beatriz", "Camila", "Daniela", "Eduarda", "Fernanda", "Gabriela",
    "Helena", "Juliana", "Larissa", "Mariana", "Patrícia", "Renata", "Sandra",
    "André", "Bruno", "Carlos", "Diego", "Felipe", "Gustavo", "João",
    "Lucas", "Marcelo", "Rafael", "Thiago", "Vinícius",
]
LAST_NAMES = [
    "Almeida", "Barbosa", "Cavalcanti", "Carvalho", "Ferreira", "Gomes",
    "Lima", "Melo", "Nascimento", "Oliveira", "Pereira", "Ribeiro",
    "Santos", "Silva", "Souza", "Vasconcelos",
]

COMMENTS: dict[Group, dict[str, list[str]]] = {
    Group.VISUAL: {
        "baixo": [
            "Não há piso tátil nem sinalização em braile.",
            "O material não é adaptado para baixa visão.",
        ],
        "medio": [
            "Tem piso tátil na entrada, mas não no restante da escola.",
            "Os professores ampliam as provas quando a família pede.",
        ],
        "alto": [
            "Sinalização em braile e piso tátil em todos os corredores.",
            "Meu filho recebe o material ampliado e usa leitor de tela nas aulas.",
        ],
    },
    Group.MOTORA: {
        "baixo": [
            "Só há escadas para o segundo andar.",
            "O banheiro não comporta cadeira de rodas.",
        ],
        "medio": [
            "Há rampa na entrada, mas a quadra continua sem acesso.",
            "O banheiro adaptado existe, mas fica longe das salas.",
        ],
        "alto": [
            "Rampas, elevador e banheiros adaptados funcionando.",
            "Minha filha circula pela escola toda com a cadeira de rodas.",
        ],
    },
    Group.INTELECTUAL: {
        "baixo": [
            "Não existe plano de ensino individualizado.",
            "As atividades são iguais para todos, sem nenhuma adaptação.",
        ],
        "medio": [
            "Há apoio em sala, mas não todos os dias.",
            "As adaptações dependem muito de cada professor.",
        ],
        "alto": [
            "Têm sala de recursos e plano individualizado de verdade.",
            "A equipe adapta as atividades e conversa sempre com a família.",
        ],
    },
    Group.AUDITIVA: {
        "baixo": [
            "Não há intérprete de Libras.",
            "Os avisos são só sonoros e os vídeos não têm legenda.",
        ],
        "medio": [
            "O intérprete de Libras só está disponível em um turno.",
            "Alguns professores sabem o básico de Libras.",
        ],
        "alto": [
            "Intérprete de Libras presente em todas as aulas.",
            "Há aulas de Libras para os colegas e alarmes visuais.",
        ],
    },
    Group.PSICOSSOCIAL: {
        "baixo": [
            "Não há acompanhamento psicológico.",
            "A escola não soube lidar com as crises e o bullying.",
        ],
        "medio": [
            "A psicóloga é atenciosa, mas vai poucas vezes por semana.",
            "O acolhimento é bom, só falta um espaço mais tranquilo.",
        ],
        "alto": [
            "Acolhimento excelente e uma sala calma para momentos de crise.",
            "Equipe preparada, com acompanhamento psicológico frequente.",
        ],
    },
}


def now_utc() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)


def random_date(rng: random.Random, start: datetime) -> datetime:
    seconds = int((now_utc() - start).total_seconds())
    return start + timedelta(seconds=rng.randint(0, max(seconds, 0)))


def backup_database() -> Path | None:
    database = Path(engine.url.database)
    if not database.exists():
        return None
    target = database.with_name(f"{database.stem}.backup-{datetime.now():%Y%m%d-%H%M%S}.db")
    source, copy = sqlite3.connect(database), sqlite3.connect(target)
    try:
        source.backup(copy)  # inclui o que ainda está no arquivo -wal
    finally:
        source.close()
        copy.close()
    return target


def clear_data(session: Session) -> None:
    """Apaga escolas, bairros, avaliações e usuários mock. Contas reais ficam."""
    for model in (ReviewGroupScore, Review, SchoolGroupScore, School, Neighborhood):
        session.execute(delete(model))
    session.execute(delete(User).where(User.email.endswith(f"@{EMAIL_DOMAIN}")))
    session.commit()


def create_users(session: Session, rng: random.Random, amount: int) -> list[User]:
    repository = UserRepository(session)
    password_hash = hash_password(DEFAULT_PASSWORD)  # um hash só, para ser rápido
    full_names = [f"{first} {last}" for first in FIRST_NAMES for last in LAST_NAMES]

    users = []
    for index, name in enumerate(rng.sample(full_names, amount), start=1):
        user = repository.create(name, f"usuario{index:03d}@{EMAIL_DOMAIN}", password_hash)
        user.created_at = now_utc() - timedelta(days=rng.randint(60, 360))
        users.append(user)
    return users


def build_scores(
    rng: random.Random, quality: dict[Group, float]
) -> list[tuple[Group, int]]:
    amount = rng.choices([1, 2, 3, 4, 5], weights=[35, 30, 20, 10, 5])[0]
    return [
        (group, min(5, max(1, round(rng.gauss(quality[group], 0.7)))))
        for group in rng.sample(list(Group), amount)
    ]


def build_comment(
    rng: random.Random, scores: list[tuple[Group, int]]
) -> str | None:
    if rng.random() < 0.25:  # parte das pessoas só dá a nota
        return None
    sentences = []
    for group, score in rng.sample(scores, min(len(scores), 2)):
        level = "baixo" if score <= 2 else "medio" if score == 3 else "alto"
        sentences.append(rng.choice(COMMENTS[group][level]))
    return " ".join(sentences)


def create_reviews(
    session: Session,
    rng: random.Random,
    schools: list[School],
    users: list[User],
    anonymous_rate: float,
) -> tuple[int, int]:
    reviews = ReviewRepository(session)
    total = anonymous = 0

    # A última escola fica sem avaliações, para testar a tela "vazia".
    for school in schools[:-1]:
        # Cada escola tem pontos fortes e fracos, para o ranking fazer sentido.
        quality = {group: rng.uniform(1.5, 4.8) for group in Group}
        amount = rng.randint(4, min(18, len(users)))
        reviewers = rng.sample(users, amount)  # sem repetir usuário na escola

        for user in reviewers:
            is_anonymous = rng.random() < anonymous_rate
            scores = build_scores(rng, quality)
            review = reviews.create(
                school_id=school.id,
                scores=scores,
                user_id=None if is_anonymous else user.id,
                observation=build_comment(rng, scores),
            )
            review.created_at = random_date(rng, user.created_at)
            total += 1
            anonymous += is_anonymous

    return total, anonymous


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--csv", type=Path, default=Path("escolas.csv"))
    parser.add_argument("--usuarios", type=int, default=40)
    parser.add_argument("--anonimas", type=float, default=0.3, help="proporção de 0 a 1")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--limpar",
        action="store_true",
        help="faz backup e apaga escolas e avaliações antes de popular",
    )
    args = parser.parse_args()

    if not 18 <= args.usuarios <= len(FIRST_NAMES) * len(LAST_NAMES):
        parser.error("--usuarios deve ficar entre 18 e 416")
    if not 0 <= args.anonimas <= 1:
        parser.error("--anonimas deve ficar entre 0 e 1")
    if not args.csv.is_file():
        parser.error(f"CSV não encontrado: {args.csv}")

    rng = random.Random(args.seed)

    with SessionLocal() as session:
        if args.limpar:
            print(f"Backup salvo em: {backup_database()}")
            clear_data(session)
        elif session.scalar(select(User.id).where(User.email.endswith(f"@{EMAIL_DOMAIN}"))):
            print("O banco já tem dados mock. Use --limpar para recriar.", file=sys.stderr)
            return 1

        summary = import_schools(args.csv, session)
        if summary.errors:
            print("\n".join(summary.errors), file=sys.stderr)
            return 2

        # Somente as escolas do CSV recebem avaliações, na ordem do arquivo.
        with args.csv.open(encoding="utf-8-sig", newline="") as file:
            names = [SchoolRepository._normalize_name(row["nome"]) for row in csv.DictReader(file)]
        by_name = {school.name_normalized: school for school in session.scalars(select(School))}
        schools = [by_name[name] for name in names]
        for school in schools:
            school.created_at = now_utc() - timedelta(days=400)

        users = create_users(session, rng, args.usuarios)
        total, anonymous = create_reviews(session, rng, schools, users, args.anonimas)
        session.commit()

    print(f"{len(schools)} escolas, {len(users)} usuários, {total} avaliações ({anonymous} anônimas).")
    print(f"Login de teste: usuario001@{EMAIL_DOMAIN} / {DEFAULT_PASSWORD}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
