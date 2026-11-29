# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
import dash

import callbacks.callbacks_studio_home
from layouts.layouts_studio_home import layout_studio_home

# ----------------------------------------------------------------------------------------------------------------------
#%% Register Page

dash.register_page(__name__, path="/studio", name="Studio", order=5, layout=layout_studio_home)
