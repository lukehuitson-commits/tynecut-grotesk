"""Publish the existing intermediate design as 500 Medium in both styles."""
from copy import deepcopy
from fontTools.ttLib import newTable
from fontTools.misc.fixedTools import floatToFixedToFloat
from verify79 import require

def apply(f):
    # There is no change to design coordinates in gvar, HVAR or GPOS.
    # Set the user-space positions once, after all drawing stages are done.
    var=f['fvar']
    axis=next(a for a in var.axes if a.axisTag=='wght')
    require('avar' not in f and (axis.minValue,axis.defaultValue,axis.maxValue)==(300,350,900),'unexpected axis')
    require([i.coordinates['wght'] for i in var.instances]==[300,350,700,900],'unexpected weight menu')
    def norm(w):
        return floatToFixedToFloat((w-350)/550,14)
    avar=f['avar']=newTable('avar')
    avar.segments={a.axisTag:{-1.0:-1.0,0.0:0.0,1.0:1.0} for a in var.axes}
    avar.segments['wght'][norm(500)]=norm(400)
    avar.segments['wght'][norm(700)]=norm(700)

    italic=bool(f['head'].macStyle & 2)
    def name(label):
        return f['name'].addName(label,platforms=((3,1,0x409),))
    medium=name('Medium')
    item=deepcopy(var.instances[2])
    item.coordinates['wght']=500.0
    item.subfamilyNameID=name('Medium Italic') if italic else medium
    if item.postscriptNameID!=65535:
        item.postscriptNameID=name('TynecutGrotesk-Medium'+('Italic' if italic else ''))
    var.instances.insert(2,item)

    stat=f['STAT'].table
    index=next(i for i,a in enumerate(stat.DesignAxisRecord.Axis) if a.AxisTag=='wght')
    records=stat.AxisValueArray.AxisValue
    bold=next(i for i,v in enumerate(records) if v.AxisIndex==index and v.Value==700)
    label=deepcopy(records[bold])
    require(label.Format==1,'unexpected STAT format for Bold')
    label.ValueNameID=medium
    label.Value=500.0
    records.insert(bold,label)
    stat.AxisValueCount=len(records)
