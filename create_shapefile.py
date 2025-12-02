#Made by:
#Thomas Adnum
#For Anditi

#qa: quick helper to create a polygon shapefile for qa markups
import os
from qgis.core import (
    QgsVectorLayer,
    QgsVectorFileWriter,
    QgsProject,
    QgsFields,
    QgsField,
    QgsWkbTypes,
    QgsCoordinateReferenceSystem,
    QgsCategorizedSymbolRenderer,
    Qgis,
)
from qgis.PyQt.QtCore import QVariant
from qgis.PyQt.QtWidgets import QFileDialog, QInputDialog
from qgis.utils import iface

#config
#add your styling path here
QML_STYLE_PATH = r"INSERT YOUR STYLE TEMPLATE PATH HERE"

def create_qa_shapefile():
    """create an empty polygon layer with an error_code field and basic styling"""

    #pick folder
    save_directory = QFileDialog.getExistingDirectory(None, "Select folder to save shapefile")
    if not save_directory:
        print("cancelled by user")
        return

    #suggest a filename prefix
    shapefile_name, ok = QInputDialog.getText(None, "Shapefile Name", "name for the new shapefile:", text="markup_zone_")
    if not ok or not shapefile_name:
        print("cancelled by user")
        return

    #get crs
    epsg_code_str, ok = QInputDialog.getText(None, "EPSG Code", "epsg code for the crs:")
    if not ok or not epsg_code_str:
        print("cancelled by user")
        return

    try:
        file_path = os.path.join(save_directory, f"{shapefile_name}.shp")
        if os.path.exists(file_path):
            iface.messageBar().pushMessage("Error", f"file already exists: {file_path}", level=Qgis.Critical)
            return

        crs = QgsCoordinateReferenceSystem(f"EPSG:{int(epsg_code_str)}")
        if not crs.isValid():
            iface.messageBar().pushMessage("Error", f"epsg code '{epsg_code_str}' is not valid", level=Qgis.Critical)
            return

        #create empty layer
        fields = QgsFields()
        fields.append(QgsField("error_code", QVariant.LongLong, "Integer64"))
        writer = QgsVectorFileWriter(file_path, "UTF-8", fields, QgsWkbTypes.Polygon, crs, "ESRI Shapefile")
        if writer.hasError() != QgsVectorFileWriter.NoError:
            iface.messageBar().pushMessage("Error", f"could not create shapefile: {writer.errorMessage()}", level=Qgis.Critical)
            del writer
            return
        del writer

        #load and put on top
        layer = QgsVectorLayer(file_path, shapefile_name, "ogr")
        if not layer.isValid():
            iface.messageBar().pushMessage("Error", "layer failed to load after creation", level=Qgis.Critical)
            return

        QgsProject.instance().addMapLayer(layer, False)
        root = QgsProject.instance().layerTreeRoot()
        root.insertLayer(0, layer)

        #apply style if file exists
        if os.path.exists(QML_STYLE_PATH):
            layer.loadNamedStyle(QML_STYLE_PATH)
        else:
            iface.messageBar().pushMessage("Warning", f"qml style file not found: {QML_STYLE_PATH}", level=Qgis.Warning)

        #remove default/empty category if present
        renderer = layer.renderer()
        if isinstance(renderer, QgsCategorizedSymbolRenderer):
            empty_idx = -1
            for i, cat in enumerate(renderer.categories()):
                if str(cat.value()) == "":
                    empty_idx = i
                    break
            if empty_idx != -1:
                renderer.deleteCategory(empty_idx)

        layer.setLabelsEnabled(False)
        layer.triggerRepaint()
        iface.layerTreeView().refreshLayerSymbology(layer.id())
        iface.mapCanvas().refresh()

        #start editing with add-feature active
        iface.setActiveLayer(layer)
        iface.actionToggleEditing().trigger()
        iface.actionAddFeature().trigger()

        iface.messageBar().pushMessage("Info", "layer created and ready for editing", level=Qgis.Info)

    except Exception as e:
        iface.messageBar().pushMessage("Error", f"unexpected error: {e}", level=Qgis.Critical)

#run directly if pasted into console
create_qa_shapefile()
