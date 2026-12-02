"""Regression checks for the historical catalog embedded in the published page."""

import json
import re
import unittest
from datetime import date
from pathlib import Path

# One line per original editorial item. Related releases, reviews or earlier
# results can have distinct dates and therefore distinct timeline points.
RECENT_TOPICS = """
orden-14409-modelos-frontera
claude-fable-mythos-acceso
claude-fable-mythos-acceso
controles-exportacion-fable-mythos
weng-leyes-escalado
gpt-5-6-vista-previa
anthropic-evaluacion-controles
datos-repetidos-escalado
ley-densificacion
regreso-fable-5
xai-spacexai
eve-laboratorio-levaduras
gpt-5-6-sol
grok-4-5
chatgpt-work
apple-demanda-openai apple-google-gemini-siri
conjetura-doble-cobertura-ciclos
gemini-3-6-flash
kimi-k3-pesos-abiertos
android-interoperabilidad-ue
incidente-hugging-face
limites-postentrenamiento-rl
informe-seguridad-ia-2026
qwen-3-8-max
flux-3-video
opus-5-actualizacion-agosto claude-opus-5
gemini-3-7-flash
gpt-5-6-control-razonamiento
openai-costo-agentes
gpt-6-astra
meta-muse
openai-navier-stokes-anuncio
navier-stokes-prioridad
gpt-6-sol-luna
claude-opus-5-5
decision-gpt-6-1-astra
gpt-6-1-sol
gemini-4-argon
openai-372-familias
mistral-large-4
gpt-6-intelligent-ui
claude-haiku-5-5
gemini-4-argon-api
meta-muse-wonder
copilot-juridico copilot-finanzas
genie-4-mundos
gemini-4-carbon-anuncio
gpt-6-1-terra
openai-yang-mills-existencia yang-mills-evaluacion-independiente
imo-plata-2024 axiom-putnam-2025
erdos-distancias-unitarias erdos-problemas-146-180 erdos-inventario-contribuciones
grafos-prueba-5000
acuerdo-seis-empresas
orden-superinteligencia
ftc-investigacion-agentes
claude-fable-5-2
gemini-4-carbon
genesis-laboratorios-autonomos
gpt-6-2-astra-sol
microsoft-modelos-mai
gemini-4-neon
inkling-2-mini
tarifas-gpt-6-noviembre
claude-ship
google-workspace-mcp
reino-unido-agentes-consumo
alpoge-claude-riemann
molecule-one-gemini-laboratorio
fars-manuscritos
paperorchestra
anthropic-aplaza-preentrenamiento
openai-limites-compartidos
aws-quick-docs-sheets-slides
siri-medios-noticias
tidal-politica-musica-generada
deepseek-api-documentos-voz
grok-bot-slack-teams
cursor-grok-build
tidal-retirada-prevista
gemini-retirada-gems
gpt-5-6-retirada-prevista
anthropic-enero-preentrenamiento
samudra-simulacion-oceanica samudrace-clima
evo-crispr-cas
evo-bacteriofagos evo-bacteriofagos-estudio
stanford-virtual-lab
gnome-estructuras-cristalinas
alphafold-3-interacciones
isodde-farmacos
""".strip().splitlines()


class TimelineCatalogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        html = (Path(__file__).resolve().parents[1] / "index.html").read_text()
        match = re.search(r'<script type="application/json" id="catalog">(.*?)</script>', html, re.S)
        cls.story = json.loads(re.search(r'id="chatbot-story">(.*?)</script>', html, re.S)[1])
        cls.events = json.loads(match[1])
        cls.by_id = {event["id"]: event for event in cls.events}

    def test_original_inventory_is_addressable(self):
        self.assertEqual(len(RECENT_TOPICS), 89)
        expected = set(" ".join(RECENT_TOPICS).split())
        self.assertEqual(expected - self.by_id.keys(), set())

    def test_chatbot_story_references_canonical_events(self):
        stops = [stop["id"] for stop in self.story]
        self.assertEqual(stops, ["turing", "eliza", "bloques-y-reglas", "telefono", "watson",
                                 "siri", "recurrentes", "transformer", "chatgpt", "herramientas"])
        for stop in self.story:
            self.assertTrue(stop["title"] and stop["body"] and stop["events"])
            for event_id in stop["events"]:
                self.assertIn(event_id, self.by_id)
        self.assertEqual(list(self.story[4]["events"]), ["watson-jeopardy"])

    def test_intervals_and_sources(self):
        self.assertEqual(len(self.events), len(self.by_id))
        starts = [event["start"] for event in self.events]
        self.assertEqual(starts, sorted(starts))
        for event in self.events:
            with self.subTest(event=event["id"]):
                self.assertRegex(event["id"], r"^[a-z0-9-]+$")
                self.assertLess(date.fromisoformat(event["start"]), date.fromisoformat(event["end"]))
                self.assertIn(event["lane"], {"systems", "society", "science"})
                self.assertTrue(event["title"] and event["body"] and event["dateLabel"])
                self.assertIn(event.get("status"), {None, "propuesta", "parcial", "pendiente", "previsto"})
                self.assertTrue(event["sources"] or event.get("status") == "pendiente")
                for source in event["sources"]:
                    self.assertRegex(source["url"], r"^https?://")
                    self.assertTrue(source["title"])

    def test_announcement_and_scheduled_date_are_separate(self):
        announcement = self.by_id["tidal-politica-musica-generada"]
        planned = self.by_id["tidal-retirada-prevista"]
        self.assertLess(announcement["start"], planned["start"])
        self.assertEqual(planned["status"], "previsto")
        self.assertEqual(self.by_id["anthropic-enero-preentrenamiento"]["precision"], "month")
        self.assertEqual(self.by_id["anthropic-enero-preentrenamiento"]["status"], "previsto")


if __name__ == "__main__":
    unittest.main()
