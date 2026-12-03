CREATE TABLE usuarios (
    id         SERIAL PRIMARY KEY,
    email      TEXT UNIQUE NOT NULL,
    senha_hash TEXT NOT NULL,
    criado_em  TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE musicas (
    id          SERIAL PRIMARY KEY,
    titulo      TEXT NOT NULL,
    artista     TEXT NOT NULL,
    duracao_seg INT  NOT NULL
);

CREATE TABLE playlists (
    id         SERIAL PRIMARY KEY,
    usuario_id INT REFERENCES usuarios(id),
    nome       TEXT NOT NULL
);

CREATE TABLE historico_reproducao (
    id         SERIAL PRIMARY KEY,
    musica_id  INT,
    usuario_id INT,
    tocado_em  TIMESTAMPTZ DEFAULT now()
);

INSERT INTO musicas (titulo, artista, duracao_seg)
SELECT 'Música ' || g, 'Artista ' || (g % 10 + 1), 120 + g
FROM generate_series(1, 30) AS g;