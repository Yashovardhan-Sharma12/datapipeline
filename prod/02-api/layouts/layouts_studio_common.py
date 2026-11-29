# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from dash import dcc, html

# ----------------------------------------------------------------------------------------------------------------------
#%% Layouts


def layout_studio_common_panels(description):
    return html.Div([
        html.Section([html.H3("Ask"), html.P(description), html.P("This stage is read-only in Foundations.")],
                     className="studio-panel studio-stack"),
        html.Section([html.H3("See"), dcc.Link("Explore the Library", href="/studio#studio-library")],
                     className="studio-panel studio-stack"),
    ], className="studio-workspace")


def layout_studio_common_release(stage):
    target = "dev" if stage == "dev" else "prod"
    steps = (
        f"Open a pull request into the {target} project",
        "Merge it in GitHub",
        f"Run {target} ContentGen",
        f"Upload to the {target} module",
    )
    return html.Section([
        html.H3("Project and module"),
        html.P("Opens after the dev module upload." if target == "prod" else "Ready once the test passes."),
        html.Ol([html.Li(label) for label in steps], className="studio-plan"),
    ], className="studio-panel studio-stack")
