adjustment251& axis251(int axis) const {
    if(!part.adjustments) {
        part.adjustments=std::make_unique<adjustment251[]>(2);
        part.ops.axes=part.adjustments.get();
    }
    return part.ops.axes[axis];
}
int readAxis251(int axis,int adjustment251::*field) const {
    auto& a=axis251(axis);
    if(part.ops.handle && !part.operate(READAXIS251,&axis)) fail251(model->file,part.id,__func__);
    return a.*field;
}
void writeAxis251(int axis,int adjustment251::*field,int value,int bit) {
    auto& a=axis251(axis);
    a.*field=value;
    a.mask|=bit;
    if(part.ops.handle && !part.operate(WRITEAXIS251,&axis)) fail251(model->file,part.id,__func__);
}
