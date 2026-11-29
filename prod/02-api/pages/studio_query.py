# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
import dash

import callbacks.callbacks_studio_query
from layouts.layouts_studio_query import layout_studio_query

# ----------------------------------------------------------------------------------------------------------------------
#%% Register Page

dash.register_page(__name__, path_template="/studio/<draft_id>/query", name="Studio query", order=5.2, layout=layout_studio_query)
