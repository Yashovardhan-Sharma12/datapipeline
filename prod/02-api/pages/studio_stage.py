# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
import dash

import callbacks.callbacks_studio_stage
from layouts.layouts_studio_stage import layout_studio_stage

# ----------------------------------------------------------------------------------------------------------------------
#%% Register Page

dash.register_page(__name__, path_template="/studio/<draft_id>/<stage>", name="Studio stage", order=6, layout=layout_studio_stage)
