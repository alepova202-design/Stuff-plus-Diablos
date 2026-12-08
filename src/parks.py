"""Reconstrucción de equipos y estadios a partir de quién juega junto (opción C, D-010).

Idea: en la parte alta (Top) lanza el equipo local y batea el visitante; en la baja,
al revés. Los jugadores que aparecen del mismo lado en muchos juegos son compañeros.
Con esa red de compañeros se agrupa a los jugadores en equipos (spectral clustering),
el equipo local de cada juego define su estadio y los equipos se enlazan entre
temporadas por los jugadores que comparten.
"""
import itertools

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from sklearn.cluster import SpectralClustering
from sklearn.metrics import adjusted_rand_score

from src.config import SEED

COLS = ["year", "game_anon_id", "Top/Bottom", "pitcher_anon_id", "catcher_anon_id", "batter_anon_id", "altitude_category"]


def team_sides(df: pd.DataFrame) -> pd.DataFrame:
    """Una fila por (juego, jugador) con su lado: 'home' o 'away'.

    Top: pitcher y catcher son locales, el bateador es visitante. Bottom: al revés.
    Si un jugador aparece en ambos lados de un juego, se queda el lado mayoritario.
    """
    top = df["Top/Bottom"].astype(str).eq("Top")
    parts = []
    for col, home_if_top in [("pitcher_anon_id", True), ("catcher_anon_id", True), ("batter_anon_id", False)]:
        side = np.where(top == home_if_top, "home", "away")
        parts.append(pd.DataFrame({"year": df.year, "game": df.game_anon_id, "player": df[col], "side": side}))
    s = pd.concat(parts).dropna(subset=["player"])
    s = s.groupby(["year", "game", "player"])["side"].agg(lambda x: x.mode().iat[0]).reset_index()
    return s


def _cooccurrence(sides: pd.DataFrame):
    """Matriz simétrica: cuántos juegos compartieron lado dos jugadores."""
    players = np.sort(sides.player.unique())
    idx = {p: i for i, p in enumerate(players)}
    rows, cols = [], []
    for _, grp in sides.groupby(["game", "side"]).player:
        ids = [idx[p] for p in grp]
        for a, b in itertools.combinations(ids, 2):
            rows += [a, b]
            cols += [b, a]
    n = len(players)
    W = coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(n, n)).tocsr()
    return players, W


def cluster_teams(sides_year: pd.DataFrame, k: int, seed: int = SEED, min_games: int = 5) -> pd.Series:
    """Asigna cada jugador de una temporada a uno de k equipos.

    Solo usa jugadores con al menos `min_games` juegos y la componente conexa
    más grande: los grupos pequeños aislados desperdician clústeres.
    """
    n_games = sides_year.groupby("player").game.nunique()
    sides_year = sides_year[sides_year.player.isin(n_games[n_games >= min_games].index)]
    players, W = _cooccurrence(sides_year)
    _, comp = connected_components(W, directed=False)
    keep = comp == np.bincount(comp).argmax()
    Wk = W[keep][:, keep]
    lab = SpectralClustering(k, affinity="precomputed", random_state=seed,
                             assign_labels="cluster_qr").fit_predict(Wk)
    return pd.Series(lab, index=players[keep], name="team")


def game_teams(sides_year: pd.DataFrame, team: pd.Series) -> pd.DataFrame:
    """Equipo local y visitante de cada juego (mayoría de sus jugadores) y su pureza."""
    s = sides_year.assign(team=sides_year.player.map(team)).dropna(subset=["team"])
    def mode_and_share(x):
        vc = x.value_counts(normalize=True)
        return pd.Series({"team": int(vc.index[0]), "share": vc.iat[0]})
    home = s[s.side == "home"].groupby("game").team.apply(mode_and_share).unstack()
    away = s[s.side == "away"].groupby("game").team.apply(mode_and_share).unstack()
    return home.add_prefix("home_").join(away.add_prefix("away_"), how="outer")


def quality(games: pd.DataFrame, alt: pd.Series) -> dict:
    """Métricas para el umbral de la opción C."""
    g = games.join(alt.rename("alt"))
    ht = g.groupby("home_team").agg(local=("alt", "size"),
                                    pureza=("alt", lambda s: s.value_counts(normalize=True).iat[0] if s.notna().any() else np.nan))
    return {
        "equipos": len(ht),
        "local_min": int(ht.local.min()), "local_max": int(ht.local.max()),
        "pureza_min": float(ht.pureza.min()),
        "juegos_local_igual_visita": int((g.home_team == g.away_team).sum()),
        "share_local_mediana": float(g.home_share.median()),
    }


def choose_k(sides_year, alt, ks=range(16, 23), seed=SEED) -> pd.DataFrame:
    """Prueba varios k y reporta la calidad de cada uno."""
    rows = []
    for k in ks:
        team = cluster_teams(sides_year, k, seed)
        q = quality(game_teams(sides_year, team), alt)
        rows.append({"k": k, **q})
    return pd.DataFrame(rows)


def stability(sides_year, k, seeds=(SEED, 1, 7, 123, 2024)) -> float:
    """ARI mínimo entre la partición con SEED y otras semillas (1 = idéntica)."""
    base = cluster_teams(sides_year, k, seeds[0])
    aris = []
    for s in seeds[1:]:
        other = cluster_teams(sides_year, k, s).reindex(base.index)
        aris.append(adjusted_rand_score(base, other))
    return float(min(aris))


def build_game_parks(df: pd.DataFrame, k: int = 20, ref_year: int = 2024) -> pd.DataFrame:
    """Tabla juego → equipo local/visitante con IDs comunes a las 3 temporadas.

    El estadio (`park_id`) se aproxima con el equipo local: supone que cada equipo
    juega de local siempre en el mismo parque (se valida con la altitud).
    """
    sides = team_sides(df)
    teams, games = {}, []
    for y in sorted(sides.year.unique()):
        s = sides[sides.year == y]
        teams[y] = cluster_teams(s, k)
        games.append(game_teams(s, teams[y]).assign(year=y))
    # enlazar cada temporada con la de referencia (y en cadena para las demás)
    maps = {ref_year: {t: t for t in teams[ref_year].unique()}}
    for y in sorted(teams):
        if y != ref_year:
            maps[y] = link_seasons(teams[ref_year], teams[y])
    out = []
    for g in games:
        y = int(g.year.iat[0])
        g = g.copy()
        for c in ["home_team", "away_team"]:
            g[c] = g[c].map(maps[y]).map(lambda t: f"T{int(t):02d}" if pd.notna(t) else None)
        out.append(g)
    res = pd.concat(out)
    res["park_id"] = res.home_team.str.replace("T", "P", regex=False)
    alt = df.groupby("game_anon_id").altitude_category.first()
    return res.join(alt.rename("altitude_category")).rename_axis("game_anon_id").reset_index()


def link_seasons(team_a: pd.Series, team_b: pd.Series) -> dict:
    """Empata equipos de dos temporadas por jugadores compartidos (asignación húngara)."""
    common = team_a.index.intersection(team_b.index)
    ct = pd.crosstab(team_a[common], team_b[common])
    r, c = linear_sum_assignment(-ct.values)
    return {ct.columns[j]: ct.index[i] for i, j in zip(r, c)}
