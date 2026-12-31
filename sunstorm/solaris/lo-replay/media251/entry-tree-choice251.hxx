// SPDX-License-Identifier: MPL-2.0
// The exploded combo uses a flat set of selectable top-level entries.
// Do not scan child iterators for every candidate in a large font list.
template<class Enabled> static int entryMove251(int count,int current,int delta,Enabled enabled) {
    if(count<=0) return -1;
    int dir=delta<0?-1:1;
    int next;
    if(current<0 || current>=count) {next=0;dir=1;}
    else next=std::clamp(current+delta,0,count-1);
    for(int i=next;i>=0 && i<count;i+=dir) if(enabled(i)) return i;
    // A page jump can land beyond the final enabled row.
    if(current>=0 && current<count)
        for(int i=next-dir;i!=current && i>=0 && i<count;i-=dir)
            if((i-current)*dir>0 && enabled(i)) return i;
    return current>=0 && current<count && enabled(current)?current:-1;
}
template<class Rows,class Text,class Enabled>
static int entryMatch251(const Rows& rows,const Text& text,bool complete,bool sensitive,Enabled enabled) {
    if(text.isEmpty()) return -1;
    int first=-1;
    for(int i=0;i<int(rows.size());++i) {
        const auto& option=rows[i].m_sItem;
        if(!enabled(i)) continue;
        if(option==text) return i;
        if(complete && first<0 &&
           (sensitive?option.startsWith(text):option.startsWithIgnoreAsciiCase(text))) first=i;
    }
    return first;
}
