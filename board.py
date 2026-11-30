"""Render the live board from the receiver state, including its controls."""
from html import escape

SEATS = (3, 7, 12)
REASONS = ("Code error", "Setup issue", "Question")


def draw(state, seat, reason, tcp, udp):
    ink, muted, teal = "#163a36", "#506963", "#126855"
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1040 718" width="1040" height="718" font-family="DejaVu Sans, Arial, sans-serif">']

    def rect(x,y,w,h,color,r=0):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{color}"/>')

    def label(x,y,value,size=16,color=ink,bold=False):
        weight = "bold" if bold else "normal"
        out.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}">{escape(str(value))}</text>')

    def button(x,y,w,title,key,active=False):
        out.append(f'<g role="button" tabindex="0" aria-label="{escape(title)}" data-key="{key}" style="cursor:pointer">')
        rect(x,y,w,34,teal if active else "#e3ede7",8)
        label(x+11,y+22,title,14,"white" if active else ink,True)
        out.append('</g>')

    rect(0,0,1040,718,"#f4f3ec")
    label(34,38,"COMPUTER NETWORKS   /   TRANSPORT LAB",14,teal,True)
    label(32,99,"Lab Help Desk",52,ink,True)
    button(865,54,138,"Run demo","demo",True)
    label(36,132,"Students request help from their seats. The TA sees who is waiting and who asked first.",17,muted)
    rect(32,159,422,295,"#ffffff",16)
    rect(470,159,538,295,"#ffffff",16)
    label(53,197,"Student desk",25,ink,True)
    label(53,230,"Choose your seat",14,muted)
    for i,s in enumerate(SEATS):
        button(53+i*118,240,108,f"Seat {s:02d}",f"seat-{s}",s==seat)
    label(53,303,"What do you need?",14,muted)
    for i,why in enumerate(REASONS):
        button(53+i*125,313,117,why,f"reason-{i}",i==reason)
    button(53,379,152,"Request help","request",True)
    status = "In queue" if any(s==seat for s,_ in state["waiting"]) else "Ready"
    label(222,402,status,15,muted)
    label(491,197,"TA queue",25,ink,True)
    label(491,228,f'{len(state["waiting"])} waiting   /   oldest request first',14,muted)
    if not state["waiting"]:
        label(491,294,"No requests waiting.",19,muted)
    for i,(s,(ticket,why)) in enumerate(state["waiting"]):
        y=250+i*57
        rect(491,y,496,49,"#f0f5ef",8)
        label(502,y+29,f"#{ticket:02d}   Seat {s:02d}",16,ink,True)
        label(655,y+29,why)
        button(869,y+7,106,"Complete",f"done-{s}-{ticket}")
    online=", ".join(f"{s:02d}" for s in sorted(state["online"])) or "none"
    label(491,437,"Online seats   /   "+online,14,teal,True)
    rect(32,471,976,225,"#193c38",16)
    label(53,509,"Receiver log",24,"white",True)
    label(565,506,f"Loopback   127.0.0.1     TCP {tcp}     UDP {udp}",14,"#c7ddd3")
    for x,t in [(54,"TIME"),(181,"PROTOCOL"),(312,"SEAT"),(417,"RECEIVED EVENT"),(758,"SOURCE → DEST. PORT")]:
        label(x,539,t,12,"#b4d7c6",True)
    for i,(clock,proto,s,detail,src,dst) in enumerate(state["events"]):
        y=566+i*25
        for x,value in [(54,clock),(181,proto),(312,f"{s:02d}"),(417,detail),(758,f"{src} → {dst}")]:
            label(x,y,value,15,("#ffe1a5" if proto=="UDP" else "#bcf3ce") if x==181 else "white",x==181)
    if not state["events"]:
        label(54,576,"Waiting for a socket event…",16,"white")
    out.append("</svg>")
    return "".join(out)
