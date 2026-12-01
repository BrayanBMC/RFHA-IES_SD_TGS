"""Universidades, programas y planes de estudio de los datos de prueba (todo sintético).

Los nombres de las universidades son los de los nodos de ejemplo del proyecto; el contenido de los syllabus
es inventado y NO representa información oficial de ninguna de ellas.
"""

# Reglas de homologación de cada IES (cada una define las suyas).
IES = [
    {"key": "UD", "name": "Universidad Distrital Francisco José de Caldas", "faculty": "Facultad Tecnológica",
     "direct_per_credit": 16, "depth": 0,
     "rules": {"min_similarity": 0.6, "partial_similarity": 0.35, "credit_tolerance": 1, "min_grade": 3.0, "max_age_years": 10}},
    {"key": "UN", "name": "Universidad Nacional de Colombia", "faculty": "Facultad de Ingeniería y Ciencias",
     "direct_per_credit": 18, "depth": 1,
     "rules": {"min_similarity": 0.65, "partial_similarity": 0.4, "credit_tolerance": 1, "min_grade": 3.5, "max_age_years": 8}},
    {"key": "PUJ", "name": "Pontificia Universidad Javeriana", "faculty": "Facultad de Ingeniería y Ciencias Económicas",
     "direct_per_credit": 20, "depth": 2,
     "rules": {"min_similarity": 0.6, "partial_similarity": 0.35, "credit_tolerance": 0, "min_grade": 3.0, "max_age_years": 5}},
    {"key": "UA", "name": "Universidad de los Andes", "faculty": "Facultad de Ingeniería y Economía",
     "direct_per_credit": 14, "depth": 3,
     "rules": {"min_similarity": 0.7, "partial_similarity": 0.45, "credit_tolerance": 1, "min_grade": 3.5, "max_age_years": 6}},
]

# prefijo del código, nombre del programa, plan de 8 semestres × 5 asignaturas (claves de subjects.py)
PROGRAMS = {
    "UD": [
        ("TEL", "Ingeniería en Telemática", [
            "calc1 alg prog1 comun ingl1", "calc2 fis1 prog2 disc ingl2", "calc3 fis2 ed prob arq",
            "edo bd so comdat metod", "redes is1 estinf telecom seg", "redes2 web sd tgs iot",
            "voz cloud is2 consti ambi", "ml proyT etica emp comp"]),
        ("IND", "Ingeniería Industrial", [
            "calc1 alg quim ii dib", "calc2 fis1 prog1 comun ingl1", "calc3 fis2 prob mat proc",
            "edo estinf ergo costos ingl2", "inv logi calid metod numer", "prod sim plantas finan consti",
            "optim admin mkt ambi rrhh", "estrat emp etica mfin dcom"]),
    ],
    "UN": [
        ("SIS", "Ingeniería de Sistemas y Computación", [
            "calc1 alg prog1 comun ingl1", "calc2 fis1 prog2 disc ingl2", "calc3 fis2 ed prob arq",
            "edo bd so algo metod", "redes is1 estinf comp seg", "sd web is2 ia tgs",
            "ml cloud numer ambi consti", "etica emp optim proyG finan"]),
        ("EST", "Estadística", [
            "calc1 alg prog1 comun ingl1", "calc2 fis1 estdesc disc ingl2", "calc3 prob progest numer fis3",
            "edo estinf muestreo proces metod", "regres series noparam expdis bd", "multiv bayes econom ia consti",
            "ml optim ambi etica mfin", "emp finan sim proyG admin"]),
    ],
    "PUJ": [
        ("ELE", "Ingeniería Electrónica", [
            "calc1 alg prog1 comun ingl1", "calc2 fis1 circ1 quim ingl2", "calc3 fis2 circ2 elecD prob",
            "edo elecA sen arq metod", "ctrl micro estinf comdat numer", "dsp comm instr potencia fis3",
            "redes ia iot ambi consti", "proyG etica emp optim finan"]),
        ("CON", "Contaduría Pública", [
            "conta1 calc1 admin comun ingl1", "conta2 mfin micro_e consti ingl2", "macro tribut estdesc dcom prog1",
            "niif cint finan prob metod", "audit costos estinf rrhh mkt", "econom polit publica comext ambi",
            "desarr estrat emp etica optim", "inv logi calid sim ergo"]),
    ],
    "UA": [
        ("ECO", "Economía", [
            "calc1 micro_e admin comun ingl1", "calc2 macro estdesc consti ingl2", "alg mfin prob conta1 metod",
            "calc3 estinf finan publica prog1", "econom desarr comext dcom etica", "series regres optim estrat mkt",
            "numer sim inv rrhh tribut", "ml cint niif audit emp"]),
        ("ADE", "Administración de Empresas", [
            "admin calc1 conta1 comun ingl1", "micro_e mfin estdesc consti ingl2", "macro conta2 prob mkt prog1",
            "finan rrhh estinf dcom metod", "costos logi calid estrat tribut", "inv prod sim comext publica",
            "emp ambi etica cint econom", "polit desarr plantas proyG audit"]),
    ],
}
