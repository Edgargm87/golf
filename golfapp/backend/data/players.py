"""
Datos iniciales: jugadores y canchas precargados.
"""

INITIAL_PLAYERS = [
    {"name": "Carlos Rodríguez",    "handicap_index": 8.5},
    {"name": "Juan Pablo García",   "handicap_index": 12.3},
    {"name": "Andrés Martínez",     "handicap_index": 5.2},
    {"name": "Felipe Torres",       "handicap_index": 18.7},
    {"name": "Santiago López",      "handicap_index": 22.1},
    {"name": "Diego Hernández",     "handicap_index": 3.4},
    {"name": "Camilo Sánchez",      "handicap_index": 15.6},
    {"name": "Sergio Reyes",        "handicap_index": 9.8},
    {"name": "Alejandro Vargas",    "handicap_index": 11.2},
    {"name": "Mauricio Castro",     "handicap_index": 7.1},
    {"name": "Ricardo Jiménez",     "handicap_index": 20.3},
    {"name": "Luis Miguel Peña",    "handicap_index": 14.4},
]

# hole_handicaps: índice de dificultad de cada hoyo (1=más difícil, 18=más fácil)
# hole_pars: par de cada hoyo (índice 0 = hoyo 1, ..., índice 17 = hoyo 18)

INITIAL_COURSES = [
    {
        "name": "Santa Fe Golf Club (Bogotá)",
        "rating": 71.2,
        "slope": 127,
        "par": 72,
        "hole_handicaps": [9, 5, 17, 3, 11, 15, 7, 1, 13, 12, 4, 16, 8, 2, 10, 18, 14, 6],
        "hole_pars":      [4, 5, 3,  4, 4,  3,  4, 4, 5,  4,  5, 4,  3, 4, 4,  3,  4,  5],
    },
    {
        "name": "Los Lagartos Country Club (Bogotá)",
        "rating": 72.4,
        "slope": 131,
        "par": 72,
        "hole_handicaps": [7, 3, 15, 1, 11, 17, 5, 13, 9, 10, 2, 16, 6, 14, 4, 18, 8, 12],
        "hole_pars":      [4, 4, 3,  5, 4,  3,  4, 5,  4, 4,  5, 3,  4, 4,  5, 3,  4, 4],
    },
    {
        "name": "Country Club de Bogotá",
        "rating": 70.8,
        "slope": 123,
        "par": 71,
        "hole_handicaps": [11, 3, 17, 7, 1, 13, 9, 5, 15, 14, 4, 18, 8, 2, 12, 16, 6, 10],
        "hole_pars":      [4,  4, 3,  4, 5, 3,  4, 4, 5,  4,  5, 3,  4, 5, 3,  4,  4, 4],
    },
    {
        "name": "Cancha Genérica (Par 72)",
        "rating": 72.0,
        "slope": 113,
        "par": 72,
        "hole_handicaps": [1, 10, 3, 16, 5, 14, 7, 12, 9, 2, 11, 4, 13, 6, 15, 8, 17, 18],
        "hole_pars":      [4, 5,  3, 4,  4, 3,  4, 5,  4, 4, 5,  4, 3,  4, 4,  3, 4,  5],
    },
]
