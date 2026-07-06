# BulkOpenAddIn.py
# Add-In that adds a toolbar command to open all STEP/STP files in a selected folder.
# Each opened document/tab is named after the original STEP file (without saving).

import os
import adsk.core, adsk.fusion, traceback

app = None
ui = None

# Global references to avoid garbage collection
handlers = []
cmd_def = None
workspace = None
panel = None
control = None

COMMAND_ID = 'BulkOpenStepFilesCmd'
COMMAND_NAME = 'Bulk Open STEP Files'
COMMAND_TOOLTIP = 'Open all STEP/STP files in a selected folder as separate documents.'


def run(context):
    """
    Called when the Add-In is started.
    Creates the command definition and adds it to the SolidScriptsAddinsPanel.
    """
    global app, ui, cmd_def, workspace, panel, control

    try:
        app = adsk.core.Application.get()
        if not app:
            return

        ui = app.userInterface

        # Create command definition if it does not already exist
        cmd_def = ui.commandDefinitions.itemById(COMMAND_ID)
        if not cmd_def:
            cmd_def = ui.commandDefinitions.addButtonDefinition(
                COMMAND_ID,
                COMMAND_NAME,
                COMMAND_TOOLTIP,
                ''  # resource folder (icon path), optional
            )

        # Connect command created handler
        on_command_created = BulkOpenCommandCreatedHandler()
        cmd_def.commandCreated.add(on_command_created)
        handlers.append(on_command_created)

        # Get Design workspace
        workspace = ui.workspaces.itemById('FusionSolidEnvironment')
        if not workspace:
            ui.messageBox('Design workspace (FusionSolidEnvironment) not found.')
            return

        # Use the SolidScriptsAddinsPanel (index 51 in your list)
        panel = workspace.toolbarPanels.itemById('SolidScriptsAddinsPanel')
        if not panel:
            ui.messageBox('SolidScriptsAddinsPanel not found.')
            return

        # Add command control to this panel
        control = panel.controls.itemById(COMMAND_ID)
        if not control:
            control = panel.controls.addCommand(cmd_def)

        ui.messageBox('BulkOpenAddIn loaded.\nLook for "Bulk Open STEP Files" in the Add-Ins panel (SolidScriptsAddinsPanel).')

    except:
        if ui:
            ui.messageBox('BulkOpenAddIn run failed:\n{}'.format(traceback.format_exc()))


def stop(context):
    """
    Called when the Add-In is stopped.
    Cleans up the UI (removes command and toolbar control).
    """
    global ui, control, cmd_def

    try:
        if control:
            control.deleteMe()
        if cmd_def:
            cmd_def.deleteMe()
    except:
        pass

    ui_local = adsk.core.Application.get().userInterface
    if ui_local:
        ui_local.messageBox('BulkOpenAddIn stopped.')


class BulkOpenCommandCreatedHandler(adsk.core.CommandCreatedEventHandler):
    def __init__(self):
        super().__init__()

    def notify(self, args):
        try:
            cmd = args.command

            # Execute handler
            on_execute = BulkOpenCommandExecuteHandler()
            cmd.execute.add(on_execute)
            handlers.append(on_execute)

        except:
            if ui:
                ui.messageBox('BulkOpen command creation failed:\n{}'.format(traceback.format_exc()))


class BulkOpenCommandExecuteHandler(adsk.core.CommandEventHandler):
    def __init__(self):
        super().__init__()

    def notify(self, args):
        try:
            do_bulk_open()
        except:
            if ui:
                ui.messageBox('BulkOpen execution failed:\n{}'.format(traceback.format_exc()))


def do_bulk_open():
    """
    Core logic:
    - Ask for a folder
    - Collect .step / .stp files
    - Import each as a new document/tab
    - Set document name from filename (no saving)
    """
    # Select folder
    folder_dlg = ui.createFolderDialog()
    folder_dlg.title = 'Select folder containing STEP files'
    dlg_result = folder_dlg.showDialog()
    if dlg_result != adsk.core.DialogResults.DialogOK:
        return

    folder_path = folder_dlg.folder
    if not folder_path or not os.path.isdir(folder_path):
        ui.messageBox('Invalid folder.')
        return

    # Collect STEP/STP files
    step_files = []
    for name in os.listdir(folder_path):
        lower = name.lower()
        if lower.endswith('.step') or lower.endswith('.stp'):
            step_files.append(os.path.join(folder_path, name))

    if not step_files:
        ui.messageBox('No STEP/STP files found in the selected folder.')
        return

    # Sort for predictable order
    step_files.sort()

    import_mgr = app.importManager
    opened_count = 0

    for path in step_files:
        try:
            step_options = import_mgr.createSTEPImportOptions(path)
            step_options.isViewOnly = False

            # Import opens the STEP as a new Fusion document/tab
            doc = import_mgr.importToNewDocument(step_options)
            if doc:
                # Name tab after filename (without extension), no save
                base_name = os.path.splitext(os.path.basename(path))[0]
                doc.name = base_name

                opened_count += 1
        except:
            if ui:
                ui.messageBox('Failed to open: {}\n\n{}'.format(path, traceback.format_exc()))

    ui.messageBox('Opened {} STEP file(s).'.format(opened_count))