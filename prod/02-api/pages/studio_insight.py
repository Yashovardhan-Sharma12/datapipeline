# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
import dash

import callbacks.callbacks_studio_insight
from layouts.layouts_studio_insight import layout_studio_insight

# ----------------------------------------------------------------------------------------------------------------------
#%% Register Page

dash.register_page(__name__, path_template="/studio/<draft_id>/insight", name="Studio insight",
                   order=5.5, layout=layout_studio_insight)
