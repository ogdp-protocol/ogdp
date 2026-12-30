-- SPDX-License-Identifier: CC-BY-4.0
-- OGDP v0.1, draft-ogdp-protocol-0.1.md, revision c8e0583.
-- Passive transport and frame analysis; manufacturer data is opaque.
local ogdp = Proto("ogdp", "Open General Device Protocol")
local tcp = Proto("ogdp_tcp", "OGDP over TCP")
local ws = Proto("ogdp_ws", "OGDP over WebSocket")
local HEADER, UDP_MAX, FRAME_MAX = 23, 1447, 65558
local HELLO = "OGDP\1"
local types = {
    [0]="Invalid", "Introduction", "Capability Announcement",
    "Capability Update", "Data", "Request", "Response",
    "Acknowledgement", "Error", "Keep-Alive", "Unavailable",
    "Stream Open", "Stream Close", "Transfer", "Reserved", "Extended"
}
local errors = {
    [1]="Malformed frame", [2]="Reserved", [3]="Unknown capability",
    [4]="Bad payload", [5]="Unauthorised", [6]="Busy", [7]="Rate limited",
    [8]="Not available", [9]="Reserved", [10]="Transfer incomplete or corrupt",
    [11]="Not implemented", [12]="Resource limit exceeded", [255]="Internal"
}
local f = {}
local function field(key, kind, label, ...)
    f[key] = ProtoField[kind]("ogdp." .. key, label, ...)
end
field("hello", "bytes", "Binding hello")
field("version", "uint8", "Version", base.DEC, nil, 0xf0)
field("type", "uint8", "Message type", base.HEX, types, 0x0f)
field("flags", "uint8", "Flags", base.HEX)
field("flags.ack_req", "bool", "ACK requested", 8, nil, 1)
field("flags.source_omitted", "bool", "Source omitted", 8, nil, 2)
field("flags.historical", "bool", "Historical", 8, nil, 4)
field("flags.timestamp", "bool", "Timestamp present", 8, nil, 8)
field("flags.reserved", "uint8", "Reserved flags", base.HEX, nil, 0xf0)
field("sequence", "uint8", "Sequence", base.DEC)
for _, addr in ipairs({"destination", "source"}) do
    field(addr, "bytes", addr == "source" and "Source address" or "Destination address")
    field(addr .. ".mid", "uint16", "Manufacturer ID", base.HEX)
    field(addr .. ".tid", "uint16", "Product type ID", base.HEX)
    field(addr .. ".did", "uint16", "Device unit ID", base.HEX)
end
field("length", "uint16", "Payload length", base.DEC)
field("timestamp", "uint64", "Raw timestamp (manufacturer-defined)", base.DEC)
field("payload", "bytes", "Payload")
field("data", "bytes", "Opaque data")
field("boot_id", "uint32", "Boot ID", base.HEX)
field("announcement_follows", "uint8", "Announcement follows", base.DEC)
field("capability_count", "uint16", "Capability count", base.DEC)
field("capability", "uint16", "Capability ID", base.HEX)
field("correlation", "uint16", "Correlation ID", base.HEX)
field("ack_sequence", "uint8", "Acknowledged sequence", base.DEC)
field("reason", "uint8", "Reason", base.HEX)
field("rate", "uint16", "Requested rate (Hz)", base.DEC)
field("error.code", "uint8", "Error code", base.HEX, errors)
field("error.missing_offset", "uint32", "First missing byte offset", base.DEC)
field("transfer.id", "uint16", "Transfer ID", base.HEX)
field("transfer.phase", "uint8", "Transfer phase", base.DEC,
    {[0]="Begin", [1]="Data", [2]="End", [3]="Abort"})
field("transfer.count", "uint32", "Total data octets", base.DEC)
field("transfer.index", "uint32", "Byte offset", base.DEC)
field("transfer.crc32", "uint32", "Advertised CRC32", base.HEX)
field("extended_type", "uint8", "Extended type", base.HEX)
field("reannounce_delay", "uint16", "Maximum re-announce delay (ms)", base.DEC)
field("assign.flags", "uint8", "Address assignment flags", base.HEX)
field("assign.mid", "uint16", "Assigned M-ID", base.HEX)
field("assign.tid", "uint16", "Assigned T-ID", base.HEX)
ogdp.fields = f

local malformed = ProtoExpert.new("ogdp.malformed", "Malformed OGDP frame",
    expert.group.MALFORMED, expert.severity.ERROR)
local invalid = ProtoExpert.new("ogdp.invalid", "Invalid OGDP field",
    expert.group.PROTOCOL, expert.severity.WARN)
local unknown = ProtoExpert.new("ogdp.unknown", "Unsupported OGDP value",
    expert.group.PROTOCOL, expert.severity.NOTE)
ogdp.experts = {malformed, invalid, unknown}

local function bad(tree, message)
    tree:add_proto_expert_info(malformed, message)
end
local function warn(tree, message)
    tree:add_proto_expert_info(invalid, message)
end
local function add(tree, key, buf, offset, length)
    return tree:add(f[key], buf(offset, length))
end
local function mark(pinfo, label)
    pinfo.cols.protocol = "OGDP"
    local current = tostring(pinfo.cols.info)
    if current == "" then pinfo.cols.info = label
    else pinfo.cols.info:append(" | " .. label) end
end

local function decode_payload(buf, o, n, t, tree, group)
    local function exact(expected)
        if n == expected then return true end
        bad(tree, string.format("Expected %d payload bytes, got %d", expected, n))
        return false
    end
    local function min(expected)
        if n >= expected then return true end
        bad(tree, string.format("Payload requires at least %d bytes, got %d", expected, n))
        return false
    end
    local function a(key, at, len) return add(tree, key, buf, o+at, len) end
    local function u(at, len) return buf(o+at, len):uint() end
    local function opaque(at)
        if n > at then a("data", at, n-at) end
    end
    if t == 1 then
        if exact(5) then a("boot_id",0,4); a("announcement_follows",4,1) end
    elseif t == 2 or t == 3 then
        if not min(2) then return end
        a("capability_count",0,2)
        local count = u(0,2)
        if not exact(2+2*count) then return end
        for i=0,count-1 do a("capability",2+2*i,2) end
    elseif t == 4 then
        if min(2) then a("capability",0,2); opaque(2) end
    elseif t == 5 then
        if not min(4) then return end
        a("capability",0,2); a("correlation",2,2)
        local cap = u(0,2)
        if cap == 0 then
            if n == 6 then a("reannounce_delay",4,2)
            elseif n ~= 4 then bad(tree,"Re-announce expects zero or two data bytes") end
        elseif cap == 1 then
            if group then warn(tree,"Address assignment requires unicast") end
            if not min(5) then return end
            a("assign.flags",4,1)
            local flags = u(4,1)
            if flags < 1 or flags > 3 then bad(tree,"Invalid assignment flags"); return end
            local expected = flags == 3 and 9 or 7
            if not exact(expected) then return end
            local i = 5
            if flags & 1 ~= 0 then
                a("assign.mid",i,2)
                local mid = u(i,2)
                if mid < 0xff00 or mid > 0xfffe then warn(tree,"Assigned M-ID outside unregistered range") end
                i = i+2
            end
            if flags & 2 ~= 0 then
                a("assign.tid",i,2)
                if u(i,2) == 0 then warn(tree,"Assigned T-ID is zero") end
            end
        elseif cap == 2 then
            if group then warn(tree,"Address release requires unicast") end
            exact(4)
        else opaque(4) end
    elseif t == 6 then
        if min(2) then a("correlation",0,2); opaque(2) end
    elseif t == 7 then
        if exact(1) then a("ack_sequence",0,1) end
    elseif t == 8 then
        if not min(3) then return end
        a("correlation",0,2); a("error.code",2,1)
        if u(2,1)==10 then
            if exact(7) then a("error.missing_offset",3,4) end
        else exact(3) end
    elseif t == 9 then exact(0)
    elseif t == 10 then if exact(1) then a("reason",0,1) end
    elseif t == 11 then
        if exact(6) then a("capability",0,2); a("correlation",2,2); a("rate",4,2) end
    elseif t == 12 then
        if exact(3) then a("capability",0,2); a("reason",2,1) end
    elseif t == 13 then
        if not min(3) then return end
        a("transfer.id",0,2); a("transfer.phase",2,1)
        local phase = u(2,1)
        if phase == 0 then
            if exact(9) then
                a("capability",3,2); a("transfer.count",5,4)
                if u(5,4) > 16777216 then warn(tree,"Transfer exceeds 16 MiB maximum") end
            end
        elseif phase == 1 then
            if min(7) then a("transfer.index",3,4); opaque(7) end
        elseif phase == 2 then
            if exact(11) then a("transfer.count",3,4); a("transfer.crc32",7,4) end
        elseif phase == 3 then
            if exact(4) then a("reason",3,1) end
        else bad(tree,"Invalid transfer phase") end
    elseif t == 15 then
        if min(1) then
            a("extended_type",0,1); opaque(1)
            if u(0,1)==0 then warn(tree,"Extended type zero is invalid")
            else tree:add_proto_expert_info(unknown,"Unrecognized extended type") end
        end
    end
end

local function frame(buf, pinfo, tree, limit)
    local n = buf:len()
    local root = tree:add(ogdp, buf())
    if n < HEADER then bad(root,"Truncated fixed header"); mark(pinfo,"Truncated header"); return end
    local first = buf(0,1):uint()
    local ver, t = first >> 4, first & 15
    add(root,"version",buf,0,1); add(root,"type",buf,0,1)
    if ver ~= 1 then
        root:add_proto_expert_info(unknown,"Unsupported frame version")
        mark(pinfo,"Unsupported version"); return
    end
    mark(pinfo,types[t])
    local flags = buf(1,1):uint()
    local flagtree = add(root,"flags",buf,1,1)
    for _, key in ipairs({"ack_req","source_omitted","historical","timestamp","reserved"}) do
        add(flagtree,"flags."..key,buf,1,1)
    end
    if flags & 0xf0 ~= 0 then warn(flagtree,"Reserved flag bits set by sender (ignored by receiver)") end
    if t==0 or t==14 then warn(root,"Invalid or reserved message type") end
    add(root,"sequence",buf,2,1)
    local function address(key,o)
        local subtree=add(root,key,buf,o,6)
        local names={"mid","tid","did"}
        local values={}
        for i=1,3 do
            add(subtree,key.."."..names[i],buf,o+2*(i-1),2)
            values[i]=buf(o+2*(i-1),2):uint()
        end
        return subtree,values[1],values[2],values[3]
    end
    local dst,dm,dt,dd = address("destination",3)
    local src,sm,st,sd = address("source",9)
    local group = dm==0 or dt==0 or dd==0
    if dd~=0 and (dm==0 or dt==0) then warn(dst,"Invalid destination wildcard shape") end
    if dm==0xffff or sm==0xffff then warn(root,"Reserved M-ID") end
    if flags & 2 ~= 0 then
        if sm~=0 or st~=0 or sd~=0 then warn(src,"SOURCE_OMITTED requires zero source bytes") end
        if t==1 then warn(src,"Introduction requires asserted source") end
        if limit==UDP_MAX then warn(src,"UDP source omission requires a stable binding identity") end
    elseif sm==0 or st==0 or sd==0 then warn(src,"Source is not fully qualified") end
    if group and flags & 1 ~= 0 then warn(root,"ACK_REQ set on group frame (ignored by receiver)") end
    if group and (t==11 or t==12 or t==13) then warn(root,"Stream or transfer requires unicast") end
    local len=buf(15,2):uint()
    add(root,"length",buf,15,2)
    add(root,"timestamp",buf,17,6)
    if flags & 8 == 0 and buf(17,6):raw() ~= string.rep("\0",6) then
        warn(root,"Timestamp bytes nonzero with TIMESTAMP clear")
    end
    local expected=HEADER+len
    if expected>limit or n>limit then bad(root,"Frame exceeds binding maximum") end
    if n<expected then bad(root,"Truncated payload")
    elseif n>expected then bad(root,"Unexpected trailing bytes") end
    local available=math.min(len,n-HEADER)
    local body=root
    if available>0 then body=add(root,"payload",buf,HEADER,available) end
    if n==expected and expected<=limit then
        decode_payload(buf,HEADER,len,t,body,group)
    end
end

local function hello_prefix(buf, offset, remaining)
    local len=math.min(remaining,4)
    return len>0 and buf(offset,len):raw()==HELLO:sub(1,len)
end
local function show_hello(buf, pinfo, tree)
    local root=tree:add(ogdp,buf(),"OGDP binding hello")
    add(root,"hello",buf,0,buf:len())
    if buf:len()==5 and buf(4,1):uint()~=1 then
        root:add_proto_expert_info(unknown,"Unsupported binding version")
    end
    mark(pinfo,"Hello")
end

-- UDP: one hello + one frame. Heuristic deliberately requires full
-- five-byte v1 hello; an explicit Decode As also diagnoses bad hellos.
function ogdp.dissector(buf,pinfo,tree)
    local n=buf:len()
    if n<5 or buf(0,5):raw()~=HELLO then
        local root=tree:add(ogdp,buf())
        pinfo.cols.protocol="OGDP"
        bad(root,"Missing or unsupported UDP hello")
        return n
    end
    pinfo.cols.info=""
    local root=tree:add(ogdp,buf(),"OGDP over UDP")
    add(root,"hello",buf,0,5)
    if n == 5 then
        bad(root,"Missing OGDP frame"); mark(pinfo,"Missing frame")
        return n
    end
    frame(buf(5,n-5):tvb(),pinfo,root,UDP_MAX)
    return n
end
ogdp:register_heuristic("udp",function(buf,pinfo,tree)
    if buf:len()<5 or buf(0,5):raw()~=HELLO then return false end
    ogdp.dissector(buf,pinfo,tree)
    return true
end)
DissectorTable.get("udp.port"):add_for_decode_as(ogdp)

-- TCP: no assumed port. A full hello enables conversation recognition.
-- Decode As handles a split hello and captures starting on frame boundaries.
-- Wireshark handles ordering/retransmissions; each pending PDU is bounded
-- by the uint16 length. Never request reassembly for snaplen truncation.
function tcp.dissector(buf,pinfo,tree)
    local n=buf:len()
    if n==0 then return 0 end
    pinfo.cols.protocol="OGDP"
    pinfo.cols.info=""
    local offset=0
    local function need(total, length_unknown)
        local remaining=n-offset
        if remaining>=total then return false end
        if pinfo.can_desegment>0 and n==buf:reported_len() then
            pinfo.desegment_offset=offset
            pinfo.desegment_len=length_unknown and DESEGMENT_ONE_MORE_SEGMENT or total-remaining
        else
            local root=tree:add(ogdp,buf(offset,remaining))
            bad(root,"Truncated TCP PDU (reassembly unavailable)")
        end
        return true
    end
    while offset<n do
        local remaining=n-offset
        if hello_prefix(buf,offset,remaining) then
            -- Request only the next bytes needed to distinguish a hello.
            if need(5) then return n end
            show_hello(buf(offset,5):tvb(),pinfo,tree)
            if buf(offset+4,1):uint()~=1 then return n end
            offset=offset+5
        elseif buf(offset,1):uint() >> 4 == 1 then
            if need(HEADER,true) then return n end
            local size=HEADER+buf(offset+15,2):uint()
            if need(size) then return n end
            frame(buf(offset,size):tvb(),pinfo,tree,FRAME_MAX)
            offset=offset+size
        else
            -- Do not guess arbitrary mid-stream boundaries.
            local root=tree:add(ogdp,buf(offset,remaining))
            root:add_proto_expert_info(unknown,"No recognized frame boundary; use a capture beginning at hello")
            return n
        end
    end
    return n
end
DissectorTable.get("tcp.port"):add_for_decode_as(tcp)
tcp:register_heuristic("tcp",function(buf,pinfo,tree)
    if buf:len()<5 or buf(0,5):raw()~=HELLO then return false end
    pinfo.conversation=tcp
    tcp.dissector(buf,pinfo,tree)
    return true
end)

-- WebSocket negotiation identifies the binding; no hello is present.
function ws.dissector(buf,pinfo,tree)
    pinfo.cols.info=""
    frame(buf,pinfo,tree,FRAME_MAX)
    return buf:len()
end
local ok, ws_table=pcall(DissectorTable.get,"ws.protocol")
if ok and ws_table then ws_table:add("ogdp.v1",ws) end
