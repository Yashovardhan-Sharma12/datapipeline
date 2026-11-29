# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
import dash

import callbacks.callbacks_studio_usage
from layouts.layouts_studio_usage import layout_studio_usage

# ----------------------------------------------------------------------------------------------------------------------
#%% Register Page

dash.register_page(__name__, path="/studio/usage", name="Studio usage", order=5.1, layout=layout_studio_usage)
