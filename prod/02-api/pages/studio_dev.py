# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
import dash

import callbacks.callbacks_studio_dev
from layouts.layouts_studio_dev import layout_studio_dev

# ----------------------------------------------------------------------------------------------------------------------
#%% Register Page

dash.register_page(__name__, path_template="/studio/<draft_id>/dev", name="Studio dev",
                   order=5.5, layout=layout_studio_dev)
