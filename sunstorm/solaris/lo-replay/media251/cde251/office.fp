CONTROL SunstormLibreOffice
{
  TYPE icon
  CONTAINER_NAME Top
  CONTAINER_TYPE BOX
  POSITION_HINTS 14
  ICON /export/home/lo37/cde251/LoSuite.m.pm
  LABEL LibreOffice
  PUSH_ACTION LoSuite
}
SUBPANEL SunstormEditors
{
  CONTAINER_NAME SunstormLibreOffice
  TITLE LibreOffice
}
CONTROL SunstormWriter
{
  TYPE icon
  CONTAINER_NAME SunstormEditors
  CONTAINER_TYPE SUBPANEL
  POSITION_HINTS 1
  ICON /export/home/lo37/cde251/LoWriter.m.pm
  LABEL Writer
  PUSH_ACTION LoWriter
}
CONTROL SunstormCalc
{
  TYPE icon
  CONTAINER_NAME SunstormEditors
  CONTAINER_TYPE SUBPANEL
  POSITION_HINTS 2
  ICON /export/home/lo37/cde251/LoCalc.m.pm
  LABEL Calc
  PUSH_ACTION LoCalc
}
CONTROL SunstormDraw
{
  TYPE icon
  CONTAINER_NAME SunstormEditors
  CONTAINER_TYPE SUBPANEL
  POSITION_HINTS 3
  ICON /export/home/lo37/cde251/LoDraw.m.pm
  LABEL Draw
  PUSH_ACTION LoDraw
}
