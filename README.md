# OGDP — Open General Device Protocol

**Status:** specification, 2026-11-30. This document is complete and self-contained: everything needed to
implement OGDP is here, and nothing in it defers to another document or another revision.

**What it is.** A transport-independent message protocol for device data — telemetry, events, state and
continuous streams — between devices and the engines that use them. It carries identity, addressing,
ordering and bytes. It does not carry meaning.

OGDP was initially developed as part of [OpZone](https://www.OpZoneAirsoft.com), where the need for a general-purpose, transport-independent device communication protocol emerged.

Although originating from OpZone's development, OGDP is intended as an independent open protocol, available for adoption, implementation and contribution by developers and manufacturers without affiliation to OpZone.

---

## 1. Principles

1. **A sender or receiver must not need to know what a capability means or how to interpret its data.** The
   protocol moves bytes between addressed devices. What a byte means is stated by the manufacturer in a
   *spec list* and imported by whoever wants to interpret it.
2. **Technically simple.** Integer addresses, a fixed header, thirteen message types, no protocol or capability
   negotiation, and no handshake a device must implement. Address assignment is a defined configuration
   exchange, not negotiation. An 8-bit microcontroller parses a frame with a struct overlay.

---

## 2. Terms

| Term | Meaning |
|---|---|
| **Device** | Anything that announces capabilities and exchanges messages. |
| **Engine** | A controller, referee system, game engine, farm system — anything that addresses devices. An engine is a device with its own address. |
| **Capability** | One numbered way of interacting with a device: a value it reports, a command it accepts, a stream it emits. |
| **Spec list** | The manufacturer's published description of what its capabilities mean (§14). Not part of the wire. |
| **Address** | 48 bits: manufacturer (16), type (16), device (16) (§3). |
| **Fully qualified address** | An address whose manufacturer, type and device fields are all non-zero: it names one individual device. |
| **Partially qualified address** | An address with at least one zero field, used to reach a set of devices. The all-zero address is the broadcast form. |
| **Frame** | One OGDP message: header, optional timestamp, payload. |

---

## 3. Identifiers and addressing

```
Address (48 bits) = Manufacturer (16) | Type (16) | Device (16)
```

- **Manufacturer** — allocated by the registry. `0x0000` is the wildcard and is never a device's value;
  `0xFF00–0xFFFE` are permanently reserved for unregistered devices; `0xFFFF` is reserved.
- **Type** — the manufacturer's product number, shared by every unit of that product. `0x0000` is the
  wildcard.
- **Device** — the unit's serial within the type. `0x0000` is the wildcard.

**A device never uses `0x0000` in any field.** Its manufacturer, type and device number are all non-zero.
`0x0000` means "any" in a destination and never identifies anything.

A zero field is a wildcard, so one destination can reach one device, a product, a manufacturer, a product
across manufacturers, or everything. An address with no zero field is a **fully qualified address** and names
one device; any address with a zero field is a **partially qualified address** and names a set:

| Address | Reaches |
|---|---|
| `0000 0000 0000` | every device — broadcast |
| `MMMM 0000 0000` | every device from manufacturer `MMMM` |
| `0000 TTTT 0000` | every device of type `TTTT`, whatever its manufacturer |
| `MMMM TTTT 0000` | every device of type `MMMM/TTTT` |
| `MMMM TTTT DDDD` | exactly one device |

Two shapes are invalid as destinations, because they would match by coincidence rather than intent: a type
wildcard requires a device wildcard (`T = 0` implies `D = 0`), and a manufacturer wildcard requires a device
wildcard (`M = 0` implies `D = 0`). The type-only form `0000 TTTT 0000` is deliberate: it reaches a product
even after its manufacturer number changes, which is what a maker buy-out looks like. Targeting by type alone
is a wider reach than targeting by manufacturer and type, and choosing between them is the sender's call. A
receiver that sees a destination of an invalid shape discards the frame.

**Matching.** A frame addressed to `A` is accepted by a device whose own address is `D` when every field of
the destination is either zero or equal to the device's:

```
(A.M == 0 or A.M == D.M) and (A.T == 0 or A.T == D.T) and (A.D == 0 or A.D == D.D)
```

Because a device never has a zero field, the all-zero destination reaches every device and no device can be
confused with a wildcard.

**No aliases, and no runtime registration step in the addressing path.** A device knows its configured numbers
from firmware or local configuration, and an engine constructs any address it needs. A peer may temporarily
reassign the manufacturer and type (§3.5), but nothing registers a device with a server, and no registry is
consulted at runtime.

**Allocation is administrative, not operational.** A manufacturer number is assigned by the registry so that
addresses stay unique, but nothing in the protocol consults the registry at runtime. A device knows its own
address from firmware; an engine uses numbers it has been given. Two participants communicate with no registry
access, no lookup and no network beyond the binding between them. Allocation is a product-code exercise, not a
dependency.

**Unregistered devices.** A device with no registry allocation MUST use a manufacturer in `0xFF00–0xFFFE`.
Those 255 values are reserved permanently: they are never allocated to a manufacturer, so an unregistered
address can never later collide with a registered one, and a device that starts in this range stays there.
An unregistered device also:

- chooses its type from `0x0001–0xFFFF`;
- chooses its device number at random from `0x0001–0xFFFF`, not sequentially, so two units of the same
  prototype do not both start at `0x0001`;
- is used for development, evaluation or a pilot only, never sold with an unregistered address; and
- accepts that a collision with another unregistered device is resolved by the operator changing one address.

A device with a registered manufacturer may use any type from `0x0001` to `0xFFFF`, because the manufacturer
prefix makes it unique across makers.

**Controller-assigned addresses.** A device is not limited to the manufacturer and type in its firmware: a
controller may assign temporary values for the duration of one boot. The device number never changes.

- The device uses its configured manufacturer and type until a controller assigns others.
- A peer assigns by sending a fully qualified request to capability `0x0001` (§7), naming a manufacturer, a
  type, or both. "Controller" is the deployment role that usually does this, not an authority the protocol grants.
- Every value assigned MUST come from the **unregistered range**: manufacturer `0xFF00–0xFFFE`, type
  `0x0001–0xFFFF`. A request that would leave the device outside that range is refused with error `0x04` and
  nothing changes — including a request that omits the manufacturer while the device's current manufacturer is
  registered, since the result would be a registered address.
- Any device supports this, whether its configured manufacturer is registered or already in the unregistered
  range. Inside that range an assigned device is indistinguishable from one that was never registered; the
  controller's mapping is the only record of which is which.
- The assignment takes effect for every frame after the response. The device uses the assigned manufacturer and
  type in its **source** address, and other participants MUST use the assigned values when addressing it in the
  **destination** field.
- An assigned address is volatile. It remains effective until the device next enters Boot (§6), until capability
  `0x0002` releases it, or until another assignment replaces it. Entering Boot restores the configured
  manufacturer and type.
- Assignment changes addressing only. It does not alter the device's underlying manufacturer, product or
  capabilities, and it does not reset its `boot_id` or its sequence.
- A partially qualified request naming `0x0001` or `0x0002` is ignored, like every other group-addressed
  request: one assignment must name one device.
- After the new values take effect the device SHOULD send `0x1` and then `0x2` from the new address, keeping
  the same `boot_id`, so that peers can learn its capabilities. A peer treats the new address as a new peer
  identity: its duplicate window and correlation table start empty, while the device's sequence continues.
- OGDP neither authenticates nor authorises assignment. A deployment that needs that uses a binding or a
  manufacturer mechanism (§11).
- Two devices may be assigned the same address; the protocol cannot detect it, and avoiding it is the
  controller's responsibility.

**Capability IDs** are 16-bit numbers whose meaning is defined by the spec list for a `(manufacturer, type)`.
`0x0000–0x000F` are reserved for this protocol (§7); `0x0010–0xFFFF` are defined by the spec list. There is no
protocol-level scoping of a capability by the form of address: any capability may be used with any addressing.

That is deliberate. A command addressed to `MMMM 0000 0000` reaches every device that maker sells, and each
device interprets the capability according to its own type's spec list. A device that does not implement the
capability ignores the frame silently, exactly as it ignores any other group-addressed command it cannot
apply. An individually addressed request naming an unknown capability is answered `0x03`.

The registry key for a product is `(Manufacturer, Type)` — 32 bits, permanent.

---

## 4. Frame

```
Offset  Size  Field
0       1     Version (4 bits) | Message type (4 bits)
1       1     Flags
2       1     Sequence
3       6     Destination address
9       6     Source address          (all zeros when SOURCE_OMITTED)
15      2     Payload length
17      6     Timestamp               (present only when TIMESTAMP)
17/23   n     Payload
```

**The header is 17 bytes, always.** Every field has one offset and one meaning, so a receiver parses it
without branching and a struct overlay is exact. One optional field exists, and it moves nothing: the
timestamp sits between the header and the payload. The header is 17 bytes, or 23 with a timestamp, and the
payload begins at that same offset.

**Byte order.** Every multi-byte integer is big-endian — most significant byte first — at every layer:
addresses, lengths, timestamps, identifiers, sequence-related fields and the CRC32. An address is a 48-bit
word whose six bytes are, in order, manufacturer-high, manufacturer-low, type-high, type-low, device-high,
device-low.

**Bit order.** Bits are numbered from the least significant bit of each octet, so flag bit 0 is mask `0x01`.
In the first octet the version occupies bits 7–4 and the message type bits 3–0.

**Version** is 4 bits, value `1`. A receiver that sees another version discards the frame and may report
error `0x02`.

The field exists so that an incompatible change is recognised rather than misparsed. Compatible additions — a
new capability, a new use of a capability range, a new extended message type — never change it. There is no
version negotiation: a sender emits one version, and a receiver either understands it or discards it. A future
incompatible version is a different protocol name on the binding, not a higher number in this field carrying
different semantics.

**Message type** is 4 bits:

| Value | Meaning |
|---|---|
| `0x0` | Invalid; discard |
| `0x1`–`0xE` | Defined in §5 |
| `0xF` | Extended: the first payload byte is the message type |

**Extended types.** `0xF` means the first payload byte is the message type. Values are allocated by this
specification when the fifteen direct types are exhausted — never by vendors — and a receiver that does not
recognise one discards the frame. `0x00` is invalid. The escape exists so the type field never has to widen. Allocation by this specification is deliberate: a
manufacturer that needs a new operation defines a capability, not a message type. Message types are the
protocol's verbs; capabilities are the device's nouns.

**Flags.**

| Bit | Mask | Name | Meaning |
|---|---|---|---|
| 0 | `0x01` | `ACK_REQ` | Wants an `0x7` acknowledgement for this frame |
| 1 | `0x02` | `SOURCE_OMITTED` | The source field is zeros; the binding identifies the peer |
| 2 | `0x04` | `HISTORICAL` | Recorded data, not a live reading (§9) |
| 3 | `0x08` | `TIMESTAMP` | A six-byte timestamp follows the header |
| 4–7 | — | — | Reserved: zero on send, ignored on receive |

**Source.** The field is six bytes in every frame. When `SOURCE_OMITTED` is set the sender MUST transmit
zeros in it, and a receiver MUST NOT read it as an address — the peer is whatever the binding says it is. When
the flag is clear the source MUST NOT be all zeros, because no device has the all-zero address (§3). This is
how a binding that already knows the peer avoids a redundant identity without changing the frame layout.

A relay, proxy, gateway or any component that carries more than one device over a single association MUST NOT
set `SOURCE_OMITTED`: the source field is the only identity that survives multiplexing, and omitting it makes
two devices indistinguishable to the receiver. Omitting the source is safe only where the binding provides a
one-to-one association.

**Sequence** is 8 bits, per peer, incremented per frame, wrapping at 256. It is a recent-window filter for
duplicates and loss. It is not an ordering authority and not a replay defence (§10).

**Length** counts payload bytes only, excluding the header and timestamp. It is what makes a frame
self-delimiting when a binding carries it across several transport units (§13). The field allows a payload of
up to 65 535 bytes, so the largest legal frame is 65 558 bytes (17 header + 6 timestamp + 65 535 payload).

Two failure cases, deliberately different:

- **Truncated** — the frame ends before `length` bytes have arrived. The receiver discards it silently. A
  partial frame is precisely the case where the source and correlation may be the corrupted bytes, so there
  is nothing trustworthy to answer.
- **Malformed** — the frame is complete but internally inconsistent: a length shorter than the fixed fields
  the message type requires, a transfer phase outside its range. The receiver answers
  `0x8` code `0x01` when the frame is a `0x5`, `0xB` or `0xD` whose correlation survived, and discards
  otherwise.

**Timestamp** is a 48-bit unsigned value. OGDP assigns it no epoch, no unit and no meaning: the spec list for
the device's type MUST define both, and a device MUST NOT set the flag unless its type's entry does. OGDP makes
no guarantee about clock accuracy, synchronisation, monotonicity, or comparability between devices. A receiver
MUST treat the value as the device's own statement, never as an ordering authority, and a device without a clock
omits the flag — the receiver then stamps arrival. Historical records SHOULD carry a timestamp when the spec
list defines one.

---

## 5. Message types

| Value | Name | Direction | Payload |
|---|---|---|---|
| `0x1` | Introduction | device → all | `boot_id u32`, `announcement_follows u8` |
| `0x2` | Capability announcement | device → all | `count u16`, then `count × capability_id u16` |
| `0x3` | Capability update | device → all | as `0x2`, and **replaces** the previous list |
| `0x4` | Data / event | either | `capability_id u16`, then opaque bytes |
| `0x5` | Request / command | either | `capability_id u16`, `correlation u16`, then opaque bytes |
| `0x6` | Response | either | `correlation u16`, then opaque bytes |
| `0x7` | Acknowledgement | either | `acked_sequence u8` |
| `0x8` | Error | either | `correlation u16`, `code u8` |
| `0x9` | Keep-alive | either | empty |
| `0xA` | Unavailable | device → all | `reason u8` |
| `0xB` | Stream open | either | `capability_id u16`, `correlation u16`, `rate_hz u16` |
| `0xC` | Stream close | either | `capability_id u16`, `reason u8` |
| `0xD` | Transfer | either | `transfer_id u16`, `phase u8`, then phase data (§9) |
| `0xE` | — | — | Reserved |

**Payload validation.** Every type has a minimum payload length, and a frame shorter than its minimum is
malformed and answered with `0x01` where a correlation survives (§4.8). Types that carry a count, a phase or
a length validate it before parsing the rest: a capability count must equal `(length − 2) / 2`, a transfer
phase must be one of 0–3, and a fixed-field type must have room for those fields. A receiver MUST NOT read
beyond the declared payload length, and MUST NOT allocate a buffer larger than the binding's maximum frame
before that frame has arrived (§4.8, §13).

**Direction is a message, not a property of a capability.** Whether a capability is something you command,
something you receive, or both, is the spec list's business. The message type says what the frame is doing.

**Group-addressed commands are legal and expected.** A `0x5` addressed to a manufacturer, a type, or every
device is accepted by every matching device. "All guns of type `MMMM/TTTT` go to safe" is one frame; that is the leverage an
engine needs.

- `ACK_REQ` MUST NOT be set on a group-addressed frame. Receivers ignore it if it is, so a group command
  cannot produce an acknowledgement storm.
- A device that cannot apply a group command to itself — wrong state, capability unavailable, or a capability
  it does not implement — silently skips it and may log locally. It does not answer, because one error per
  device is noise. If the engine needs per-device confirmation, it addresses the devices individually.
- A capability MAY be declared **unicast-only** in the spec list. A device MUST then ignore a group-addressed
  Request naming it, silently, for the same reason: group requests produce no replies. An individually
  addressed Request is answered normally. This is the manufacturer's judgement: "set fire mode" is group-safe,
  "fire one shot" is not.

**Broadcast from a device** is limited to `0x1`, `0x2`, `0x3` and `0xA` — lifecycle only. Every other frame a
device sends must name at least a manufacturer and type, or a device. An engine may broadcast anything.

**Replies.** A message type either expects an answer or it does not, and that is part of the type:

| Type | Answer |
|---|---|
| `0x5` request / command | `0x6` or `0x8`, always — unless group-addressed |
| `0xB` stream open | `0x6` carrying the accepted rate, or `0x8` |
| `0xD` transfer | none; a failure is reported with `0x8` when it is detected |
| every other type | none |

An acknowledgement (`0x7`) is **not** an answer. It confirms that a frame arrived (§10) and says nothing about
whether a request was accepted or its payload was valid.

**Correlation.** A `0x5` carries a requester-chosen 16-bit `correlation`, unique among that requester's
in-flight requests; `0x6` and `0x8` echo it. Several requests may be outstanding at once. The full rules —
scope, reuse, timeout and late responses — are in §10.

**Group-addressed replies.** A group-addressed `0x5` is answered by nobody, because one reply per device is a
storm and most group commands need no confirmation. The single exception is capability `0x0000`: its
announcement is sent **unicast to the requester** — or, where `SOURCE_OMITTED` is set, over the binding that
identifies it. That is how one broadcast discovers a whole network without producing one broadcast per device.
Responses to a group-addressed request are never sent to the group.

**Keep-alive.** `0x9` exists because a shared medium has no connection state to observe: on a radio or a
datagram binding, silence is the only signal that a device has gone, and there is no link layer to report it.
On a connection-oriented binding it is unnecessary and a receiver MAY ignore it. The interval is the
binding's, not the protocol's.

---

## 6. Lifecycle

1. **Boot.** The device starts with its configured manufacturer and type, a sequence of zero, and a new
   `boot_id`. Any assignment made in a previous boot is gone.
2. **Transport** — the binding establishes a link, or provides a shared medium.
3. **Introduction** (`0x1`). Two fields:
   - `boot_id` — 32 bits, different on every boot, ideally random. It is what distinguishes a reboot from a
     duplicate frame, and a reboot resets the sequence.
   - `announcement_follows` — `1`: an announcement will follow within two seconds. `0`: it will not. Any other
     value MUST be treated as `1`. A receiver that has not seen one within that window MAY ask through
     capability `0x0000`.

   There is no clock field. A timestamp in the frame is meaningful only if the device's spec list defines it
   (§4.6), and OGDP never interprets it.
4. **Capability announcement** (`0x2`) — the capability ID list.
5. **Registration** — the engine records the device. Entirely the engine's business; no device tracks another,
   and nothing in the handshake requires the device to know it has been registered.
6. **Operation** — `0x4` data, `0x5`/`0x6` request and response, `0xB`/`0xC` streams, `0xD` transfers, `0x3`
   when capabilities change.
7. **Absence** — `0x9` keep-alive at the binding's interval, `0xA` on deliberate departure. Silence beyond the
   binding's timeout means unavailable, which is **not** the same as a state of zero. Streams held by an
   unavailable device are closed by the engine.
8. **Reconnection.** A device that reconnects sends `0x1` and then `0x2`, or `0x3` if its capabilities changed
   while it was away. An engine **retains** the capability list across a disconnect, because a lost link is not
   a capability change: it closes streams and marks values stale, but does not forget the device until the
   binding or the operator says so. A different `boot_id` means the device rebooted — the engine resets its
   sequence and duplicate state for that source and expects a fresh announcement.

**A missed announcement.** On a lossy medium a receiver may see Data or Requests from a device whose
announcement never arrived. The absence of a capability list is not an empty list: the receiver MUST NOT
interpret Data, and MUST answer a Request naming a capability it has no list for with `0x03`. It SHOULD request
an announcement through capability `0x0000`, and until one arrives it may log the Data as uninterpreted while
treating the peer as addressable but opaque.

**There is no handshake.** Nothing above requires an acknowledgement, a registration step, or an engine to be
present. A device announces, operates and is forgotten when it stops; an engine that never sees `0x1` still
works with the devices it already knows. Introduction and announcement are informational — they tell, they do
not negotiate, and they are safe to repeat.

---

## 7. Capabilities

A capability is a 16-bit ID and nothing else on the wire. IDs `0x0000–0x000F` are reserved for this protocol;
`0x0010–0xFFFF` are defined by the spec list for a `(manufacturer, type)`. The protocol applies no scoping by
address form: any capability may be used with any addressing.

**Protocol capabilities.** Three capabilities are implicit on every device — `0x0000`, `0x0001` and `0x0002`.
A device need not list them in an announcement, and a receiver MUST treat them as implemented whether or not
they appear; listing them is harmless. Two are defined here, and a device MUST implement both:

- **`0x0001` Assign address.** Request payload: one flags octet, then a 16-bit value for each bit set. Bit 0
  means a manufacturer follows, bit 1 a type follows; bits 2–7 are reserved and MUST be zero. The payload is
  therefore exactly 3 octets when one bit is set and 5 when both are; any other length, or any reserved bit set,
  is answered `0x04`. Each value MUST be non-zero and from the unregistered range of §3. A successful assignment
  is answered with an empty `0x6` sent to the **old** address; the new values apply to every frame after that
  response (§3).
- **`0x0002` Release address.** Empty request payload. The device returns to its configured manufacturer and
  type, and answers with an empty `0x6` sent to its current address.

`0x0003–0x000F` are reserved for future protocol capabilities and MUST NOT be defined by a manufacturer. Any
peer may send `0x0001` and `0x0002`; "controller" describes the deployment role that typically does, not an
authority the protocol grants.

`0x0000` is reserved on every device: a `0x5`
request to it with an empty payload means **"re-announce your capabilities"**, answered with `0x2`. That is
how an engine that joins a network later enumerates it, and it is one of the capabilities every device must
implement. It may be group-addressed, so one broadcast discovers a whole network. It is implicit and need not
appear in an announcement; a `0x4` naming it is ignored; a payload on the `0x5` is ignored rather than treated
as an error.

`0x3` replaces the list wholesale. A delta would need version numbers the protocol otherwise avoids, and a
device's capability set changes rarely.

**Nothing about meaning is on the wire.** No name, no unit, no scale, no range, no enum label, no default, no
direction, no payload format. A capability is an ID and bytes; whether those bytes are a temperature, a
position or a signature is entirely the spec list's business (§14). The protocol never reads a payload to
decide anything — not to validate it, not to route it, not to authorise it.

An announcement is processed as follows:

- A receiver MUST deduplicate IDs. `0x0000` in a list MUST be ignored, because it is implicit.
- **Length must match the count.** A `0x2` or `0x3` whose payload is not exactly `2 + 2 × count` is malformed
  and discarded silently, because an Announcement carries no correlation to answer with (§12). A count of zero
  is valid and means the device currently exposes no capabilities.
- A capability absent from a later announcement is **removed**. Any stream open on it is closed by both sides;
  an outstanding Request naming it is answered with `0x08` Not available (or abandoned by the requester); a
  Response or Data frame naming it is discarded; and the engine discards values it held for it. The device
  itself is not reset and its other capabilities continue.
- A receiver MUST retain IDs it does not recognise. They are addressable even when nothing can interpret
  them; interpretation needs the spec list, not recognition.
- An announcement received while the previous one is still being processed replaces it; the later one wins.

An unknown capability ID in a `0x4` is ignored; in a `0x5` it is answered with error `0x03`.

---

## 8. Streams

A stream is a continuous flow of `0x4` frames for one capability, and it exists only between `0xB` and
`0xC`.

- **One stream per capability.** The capability ID is the stream's identity; two concurrent streams of one
  capability are not expressible and not needed.
- **Opening is a request.** `0xB` carries `capability_id`, `correlation` and `rate_hz`. The receiver answers
  `0x6` carrying the rate it will actually deliver (`rate_hz u16`), or `0x8` code `0x08` if it cannot stream
  that capability now. It may accept a lower rate than asked; it must not accept a higher one than the
  capability declares.
- **`rate_hz` is a rate, not a schedule.** `0` asks for "as fast as the capability declares". A sender may
  deliver slower than it promised — a stream is best effort — and the receiver measures what actually arrives.
- **Opening an open stream renegotiates.** `0xB` for a capability already streaming is not an error: it sets a
  new rate and is answered like a first open. No close, no teardown, and no samples are lost beyond those
  already in flight.
- **Closing is `0xC`.** Either side may close at any time, with a reason byte. A close for a capability that is
  not streaming is ignored. Simultaneous closes are harmless: the second is a no-op.
- **Failure closes it.** A device that can no longer serve a stream sends `0xC` with reason `0x02`; an engine
  that receives nothing for three expected intervals treats it as closed. Either side may reopen.
- **Data before the answer is not stream data.** A `0x4` for a capability is stream data only while that
  receiver has the stream open. Before the answer, and after a close, it is an ordinary event for that
  capability and is handled as one. That is why `0x4` carries no stream identifier: whether it is stream data
  is decided by the receiver's stream table, not by the frame.
- **Stream data is best effort.** Frames may be lost and are not retransmitted; `sequence` shows the gaps, the
  binding's ordering applies, and there is no flow control beyond the binding's. A capability whose values must
  arrive reliably is read with `0x5`, or delivered in bulk with `0xD`.

---

## 9. Historical data and transfers

Two mechanisms, for two different jobs.

**A single recorded value** is a `0x4` with `HISTORICAL` set and a timestamp. The flag means "do not treat
this as the present": a message with `HISTORICAL` set MUST NOT update live presence and MUST NOT fire a rule.
It is appended to the log with its own time, and a replay may evaluate it. Without that split, a backfill
teleports a participant.

**A backlog** is a `0xD` transfer, which frames a set of records so a receiver can tell a complete dump from a
partial one:

| Phase | Payload after `transfer_id u16`, `phase u8` |
|---|---|
| `0` Begin | `capability_id u16`, `count u32` |
| `1` Data | `index u32`, then bytes |
| `2` End | `count u32`, `crc32 u32` |
| `3` Abort | `reason u8` |

**What the numbers mean.** `index` is a **byte offset** into the transfer's data, counting from `0` at the
first byte of the first data chunk. `count` is the **total number of data bytes**, not a number of records. The
bytes are an opaque stream; records live inside it and are defined by the spec list. `transfer_id` is chosen by
the sender, is 16 bits, and is unique among that sender's in-flight transfers; it may be reused once a transfer
has ended.

**Ordering and gaps.** Data chunks MUST be sent in increasing `index` order. A receiver MAY buffer a chunk that
arrives early, but MUST fail the transfer if a gap remains at the end, or if a chunk conflicts with bytes it has
already accepted at the same offset. A chunk that duplicates bytes already received, byte for byte, is ignored.
A chunk that overlaps accepted bytes with identical content is accepted and only the new bytes are kept; an
overlap whose content differs fails the transfer, because the sender has sent two versions of the same byte.

**Completion is atomic.** A transfer is complete only when `End` arrives with a `count` equal to the bytes
received and a matching `crc32`. Until then the receiver holds the bytes and delivers nothing: a partial
backlog must not appear as half a history. On completion the records become available to the engine in one go.

**Failure.** A receiver that detects a gap, a count mismatch or a CRC mismatch sends `0x8` with the
`transfer_id` as its `correlation` and code `0x0A`. The sender then restarts from offset `0` with a new
`transfer_id`; **an interrupted transfer does not resume**, because resuming would need per-chunk state the
protocol does not carry. Either side may send `Abort` (phase `3`) at any time, and the receiver discards
everything held.

**CRC32.** IEEE 802.3 / zlib: polynomial `0x04C11DB7`, reflected form `0xEDB88320`, initial value `0xFFFFFFFF`,
input and output reflected, final XOR `0xFFFFFFFF`. The 32-bit result is transmitted big-endian like every other
integer.

**Size and concurrency.** The protocol maximum is 16 MiB per transfer. A receiver MUST refuse a Begin whose
`count` exceeds its limit with error `0x0C`, and MUST NOT allocate `count` bytes up front: data is buffered as
it arrives, and the only guaranteed allocation is one maximum-size frame. At most one transfer may be in
flight per sender and capability; a second Begin while one is active is refused with `0x06` Busy.

A receiver MUST also bound the total memory it commits to transfers across all peers and capabilities, and
refuse a Begin with `0x0C` when that bound would be exceeded. 32 MiB is a sensible default; an implementation
that chooses another value MUST document it.

**Timeouts and cleanup.** A transfer with no Data for 30 seconds is abandoned by the receiver, which discards
everything held and MAY send `0x0A`. The sender may then restart. The buffer is freed on completion, on abort
and on timeout. A transfer that has been abandoned for a further 30 seconds is forgotten entirely.

**Transfer identifiers.** An identifier MUST NOT be reused while its transfer is active. After completion,
abort or timeout it MAY be reused; a receiver that has forgotten the transfer treats the identifier as new.

**CRC is not security.** The CRC detects accidental corruption and truncation. It is not a signature, it does
not authenticate the sender, and anyone who can inject frames can recompute it. Authentication and integrity
against an adversary are the binding's business (§11).

**Historical by definition.** Every record delivered by a transfer is historical: it MUST NOT update live
presence and MUST NOT fire a rule, whether or not the frames carried the `HISTORICAL` flag. The device's
timestamp says when the record happened; the engine records when it arrived, separately, and must not treat the
device's clock as trusted ordering.

**Not a stream.** There is no rate and no credit. Chunks may be acknowledged individually if the sender sets
`ACK_REQ`, but the CRC is what decides whether the transfer succeeded.

---

## 10. Ordering, acknowledgement, duplicates, correlation

**Sequence.** 8 bits, per peer, starting at `0` on each boot and incrementing per frame sent, wrapping
255 → 0. A reconnection within the same boot continues the count; a reboot starts again at `0`, and `boot_id`
is what makes that distinguishable. At 50 Hz a wrap is five seconds and at 200 Hz it is 1.3 seconds, which is
why the sequence is a filter and not a guarantee.

**Peer identity.** A peer is identified by its source address, except where `SOURCE_OMITTED` is used: there
the binding association is the identity — the connection, link or characteristic handle — and it must be
stable for the lifetime of that association. Duplicate windows and correlation tables are keyed by that
association identity, so two associations are two peers even when both omit the source. A binding that cannot
supply a stable association identity MUST NOT permit `SOURCE_OMITTED`.

**Boot identity.** `boot_id` travels only in the Introduction. A receiver stores the most recent `boot_id` per
peer and applies it to every later frame from that peer. A peer whose first frames arrive before its
Introduction is accepted under the existing window with the boot id unknown; the first Introduction then
adopts that id without resetting the window. A later Introduction with a different id resets the window. If
the Introduction after a reboot is lost, the first frames of the new boot may be discarded as too old until a
resynchronising frame is accepted; the window recovers then, and the stale boot id is replaced at the next
Introduction.

**Duplicate detection.** A receiver keeps one window per peer, as peer identity is defined above. State is two
values: `hi`, the sequence one
past the highest accepted, and `seen`, a 32-bit map in which bit *i* means `(hi − 1 − i) mod 256` was accepted.
On a frame with sequence `S` and boot `B`:

```
if no state for this source, or B != stored boot_id:
    boot_id = B; hi = (S + 1) mod 256; seen = 1; accept

d = (S - hi) mod 256
if d == 0:                      # the expected frame
    accept; hi = (hi + 1) mod 256; seen = ((seen << 1) | 1) & 0xFFFFFFFF
elif d < 32:                    # ahead by 1..31: accept and jump
    # shift in a 64-bit intermediate: at d = 31 the result is 1
    accept; seen = (((uint64)seen << (d + 1)) | 1) & 0xFFFFFFFF; hi = (S + 1) mod 256
elif d >= 224:                  # behind by 1..32
    back = 256 - d
    if seen & (1 << (back - 1)): duplicate
    else: accept as late; seen |= 1 << (back - 1)
elif d < 128:                   # ahead by 32..127: resynchronise
    accept; hi = (S + 1) mod 256; seen = 1
else:                           # behind by 33..128
    discard silently
```

A **duplicate** is discarded without executing anything — a repeated command must never fire twice. If it
carried `ACK_REQ` and the original was acknowledged, the receiver SHOULD acknowledge it again, because a lost
acknowledgement is the usual reason a duplicate exists. A frame **behind by more than the window** is
discarded silently: it is too old to be useful and may be a replay. A frame **ahead by 32 or more** is
accepted and the window resynchronises, because the alternative is to lose a source for the rest of its boot.

The window is reset by an Introduction carrying a different `boot_id`. If that Introduction is missed on a
lossy medium, the first frames after a reboot may be misclassified; this is accepted, because the sequence is
a filter and not a guarantee.

**Acknowledgement.** `0x7` confirms that a frame arrived and that its header parsed. It says nothing about the
payload and nothing about whether a request was accepted — that is what `0x6` and `0x8` are for. It carries the
acknowledged `sequence` and no other state. A sender SHOULD NOT request one on a binding that already delivers
reliably (TCP, WebSocket, BLE indications); it exists for datagrams and radios. A receiver MUST answer
`ACK_REQ` unless the binding's flow control prevents it, in which case the sender treats the frame as lost.

An acknowledgement names exactly one sequence. At most 32 frames are in flight, so no two share a sequence:
the sender matches the acknowledgement to the single outstanding frame with that value and ignores one that
matches none. An acknowledgement never covers more than one frame, and a wrapped sequence cannot be confused
while the window is smaller than 256.

**Retransmission.** A retransmission is the same frame again: same `sequence`, same `correlation`, same payload,
and the same timestamp when one is present. At most one retransmission is permitted, after a binding-defined
timeout — about twice the expected round trip, 200 ms on a wired or Wi-Fi link and a second or more on radio.
On exhaustion the sender treats the frame as unacknowledged and tells its own application; it MUST NOT keep
trying. Reliability is bounded by design, which is why the sequence is not a replay defence.

**Correlation.** A `0x5` carries a requester-chosen 16-bit `correlation`. It is unique among that requester's
in-flight requests to that destination; the same value may be used towards a different peer. A `0x6` or `0x8`
is matched to the outstanding request by the pair (peer identity, `correlation`) — which is why a Response needs
no capability identifier: the request it answers is already known from the pair.

- **Simultaneous requests** are independent. A requester may have up to 65,535 outstanding to one peer, and
  each carries its own correlation.
- **Out-of-order responses** are normal and are matched by correlation, not by arrival order.
- **Timeout** is the requester's choice; it is not a protocol timer. On timeout the requester discards the
  entry and MAY reuse the value. A response that arrives afterwards matches no outstanding request and MUST be
  discarded silently.
- **Reuse** of a value while its request is outstanding is forbidden; after completion or timeout it is free.
- **Reboot or lost connectivity** clears the table. A requester MUST discard every outstanding entry when a
  source's `boot_id` changes or the binding reports a disconnect, and MAY restart its numbering at zero,
  because the peer keeps no per-request state between frames.
- **A Response for an unknown correlation is discarded silently**, never answered with an Error: one error
  would generate another, and a late response is not a fault.

**Group addresses.** `ACK_REQ` MUST NOT be set on a group-addressed frame and receivers ignore it if it is. A
group-addressed `0x5` is answered by nobody except capability `0x0000`, whose announcement goes unicast to the
requester (§5). Group commands therefore produce no replies, by design.

**Ordering.** The binding's: TCP and WebSocket preserve it, a radio may not. A receiver that needs order buffers
by `sequence`.

**Replay.** Not defended here. The sequence wraps and an attacker can choose it, so replay protection belongs to
the binding's authentication. A binding that cannot authenticate its peer is unsuitable for commands (§11), and
an engine that needs a defensible record keeps its log.

---

## 11. Security

Security is a property of the **binding**. OGDP negotiates none of it and carries no signature of its own.

**Four different things, often confused.** A binding decides which of them it provides:

| Property | Question it answers | Provided by |
|---|---|---|
| **Integrity** | Were the bytes changed in transit? | The binding's checksum or AEAD |
| **Authentication** | Which peer sent this, really? | The binding's pairing, TLS certificate, or pre-shared key |
| **Confidentiality** | Can anyone else read it? | The binding's encryption |
| **Authorisation** | Is this peer *allowed* to do that? | The device, from the spec list's declarations; OGDP defines none |

**Every binding MUST document what it provides.** Its specification must state, for each of the four
properties, whether the binding provides it and how. A binding that says nothing is not a binding an
implementer can choose safely, and choosing one is the implementer's responsibility: this protocol cannot
detect that a medium is unauthenticated, cannot tell whether a peer is entitled to a capability, and does not
attempt to.

**Guidance, not protocol.** The following are consequences of the above, not mechanisms OGDP implements. They
are stated because getting them wrong is a deployment failure, and a protocol that stays silent about them
invites one:

- **An unauthenticated binding is unsuitable for commands.** The device cannot distinguish a command from a
  legitimate peer from one injected by anyone else. Implementations SHOULD refuse to enable actuator
  capabilities unless the binding authenticates its peer, and SHOULD document the requirement. This is a
  deployment decision; the protocol has no way to enforce it.
- **`SOURCE_OMITTED` needs identity from somewhere.** The field is zeros, so the peer is whatever the binding
  says it is. A binding that cannot authenticate its peer MUST NOT permit `SOURCE_OMITTED`.
- **Group-addressed commands amplify any weakness.** One injected frame can change a whole class of devices.
  Deployments that carry them SHOULD use an authenticated binding; the unicast-only declaration protects
  capabilities that are unsafe even when authenticated.
- **Authentication is not permission.** A paired peer is not thereby allowed to fire a pyro channel, change a
  fire mode, or write a value. Permission is per capability, declared in the spec list and enforced by the
  device; the binding only establishes who is asking.
- **Address assignment is not authenticated by OGDP.** Any peer on the binding can issue `0x0001` or `0x0002`
  unless the implementation or the binding prevents it. A deployment that needs that protection gets it from
  the binding or from a manufacturer mechanism; OGDP neither provides nor checks it.
- **There is no signature in the frame, deliberately.** A signature would cost 64 bytes on every signed frame,
  a key per unit, and a distribution problem the registry would have to solve — and it would still not prove
  that a human acted, that the unit had not been cloned, or that the frame was sent only once. The binding is
  where authentication belongs, and every transport that matters already has it.
- **A manufacturer that needs signed payloads defines a capability for it.** The signature sits inside the
  payload, the protocol carries it opaquely, and the consumer verifies it against the key published in the spec
  entry. Key rotation, revocation and compromise are that capability's business too.
- **What a signature would establish, if it were used.** Integrity of the bytes since signing, and that the
  signer held the private key. Not intent, not uniqueness, not authorisation, not confidentiality.
- **Replay is the binding's problem.** `sequence` wraps and an attacker can choose it, so it cannot stop a
  replay. The binding's authentication is the defence, or there is none.
- **Confidentiality is the binding's job.** A frame carried over an unencrypted medium is readable by anyone on
  it; the protocol does not pretend otherwise.

---

## 12. Errors

`0x8` carries the `correlation` of the failed request and a code:

| Code | Meaning | Class |
|---|---|---|
| `0x01` | Malformed frame | permanent for that frame |
| `0x02` | Unsupported protocol version | permanent until one side is upgraded |
| `0x03` | Unknown capability | permanent |
| `0x04` | Bad payload | permanent for that payload |
| `0x05` | Unauthorised | permanent until the peer's permission changes |
| `0x06` | Busy | retryable |
| `0x07` | Rate limited | retryable after a delay |
| `0x08` | Not available | transient: the capability may return |
| `0x09` | Reserved | — |
| `0x0A` | Transfer incomplete or corrupt | retryable: restart the transfer |
| `0x0B` | Not implemented | permanent |
| `0x0C` | Resource limit exceeded | permanent until the request is smaller |
| `0xFF` | Internal | transient |

**When an error may be sent.** Only for a frame that carries a correlation — `0x5`, `0xB` or `0xD`. Those are
the only types where the sender is waiting for something. A malformed `0x4`, a stray data frame or an
unparseable header is **discarded silently**, because there is no correlation to answer with and a reply would
itself be guesswork. An `0x8` is never answered with another `0x8`.

**Retryability is a hint, not a schedule.** A retryable code may succeed if tried again; a permanent one will
not, unless the peer's state changes. The protocol defines no backoff: the requester decides, and the
correlation rules (§10) are what stop it retrying forever.

A device answers an unknown capability with `0x03`; it does not silently ignore a request. Data (`0x4`) for an
unknown capability is ignored, because there is nothing to answer.

---

## 13. Transport bindings

A binding defines four things: how a frame maps onto its own units, the largest frame it can carry, what it
already guarantees, and how it handles a frame that will not fit. OGDP has no fragmentation of its own.

| Binding | Protocol name carried by | Unit | Largest frame | What it guarantees |
|---|---|---|---|---|
| `wss` | `Sec-WebSocket-Protocol: ogdp.v1` | one binary message per frame | 65,558 | ordering, delivery, integrity; TLS authentication if configured |
| TCP | `"OGDP"` and a version byte, then frames back to back | byte stream | 65,558 | ordering, delivery, TCP checksum |
| UDP | `"OGDP"` + version 0x01, then the frame | one datagram per frame | 1,447 | nothing |
| BLE GATT | service UUID (see below) | byte stream over two characteristics | 4,096 | ordering per notification, link CRC; integrity only with bonding |

**TCP.** A byte stream with no message boundaries. The initiator sends the hello — the four ASCII octets
`O`, `G`, `D`, `P` (0x4F 0x47 0x44 0x50) followed by the version octet 0x01 — immediately after the connection
is established and before any frame. A receiver MUST discard bytes until it has seen a valid hello, and MUST
close the connection if the version is not 1. Frames then follow back to back: the receiver reads 17 bytes of
header, then `length` bytes of payload, and repeats. Frames may be split or coalesced arbitrarily. Its maximum
frame is the protocol maximum, 65,558.

**UDP.** One datagram carries exactly one frame, and **every datagram begins with the five-octet hello**,
because a datagram binding has no association in which to remember it. A datagram whose first five octets are
not a valid hello, or whose version is not 1, is discarded. The hello counts toward the datagram: 1,452 octets
of IP payload leaves room for IPv6 headers on a 1,500-octet MTU, so the maximum frame is 1,447. A datagram
longer than the frame it declares is malformed and discarded; a datagram shorter than the declared length is a
truncated frame and discarded silently (§4). Loss, duplication and reordering are expected, so a sender that
cares sets `ACK_REQ`. There is no protocol-level fragmentation, and IP fragments are not a substitute.

**WebSocket.** One binary message carries exactly one frame. WebSocket handles its own fragmentation; OGDP
never splits a frame across messages, and a receiver does not parse across them. The maximum is the protocol
maximum, 65,558, unless the implementation declares a lower one. A message whose declared length exceeds the
implementation's maximum is rejected without buffering it.

**BLE GATT.** The service UUID is `e03396d6-213d-4dd8-a44a-ee7c8a4fcf33`; a device that advertises puts it in
the advertisement, and it is always present in the GATT table. Two characteristics carry the frame byte stream:

| Characteristic | UUID | Properties |
|---|---|---|
| Device to engine | `b6f8c9d6-f185-4c4c-a1c5-e866c89bcf42` | Notify; Indicate at the device's option |
| Engine to device | `7706f3cc-b8dc-4cb1-9b57-3597e24b7cf2` | Write, Write Without Response |

A frame may span any number of notifications or writes on its characteristic, and the receiver reassembles by
the header's `length`. Frames are not interleaved: one frame is completed on a characteristic before the next
begins on it. MTU must be negotiated to at least 185 (182 usable); at the 23-byte default a 17-byte header
leaves three bytes of payload, which is not a usable frame. Notifications give throughput, indications give
per-frame confirmation. The binding's maximum frame is 4,096 octets, chosen so a receiver's reassembly buffer
is bounded regardless of what a peer declares. These three UUIDs are fixed by this specification and are never
reassigned.

**Resource limits.** Every receiver MUST know its binding's maximum frame size before it reads a length, and
MUST reject, without allocating, any frame whose header plus payload would exceed it. A length field is
untrusted input: allocating on it before the bytes arrive is how a peer exhausts a peer's memory. A partial
frame that stops advancing for the binding's reassembly timeout — 10 seconds is RECOMMENDED — is discarded and
its buffer freed. An oversized frame is refused with `0x0C` when the frame is a `0x5`, `0xB` or `0xD` whose
correlation survived, and discarded otherwise.

**What every binding must state, and no binding may omit:** the largest frame it can carry, whether order is
preserved, whether delivery is reliable, whether it fragments and how it reassembles, and what integrity,
authentication and confidentiality it provides. A binding that cannot satisfy a guarantee a deployment needs is
the wrong binding, not a protocol problem.

**`SOURCE_OMITTED`** zeroes the source field for bindings where the peer is already known (a BLE link, a
WebSocket). The layout does not change: the field is still six bytes, still at offset 9. A shared medium always
carries the source, and a binding that cannot authenticate must discard frames that omit it (§11).

---

## 14. The spec list

The registry is a git repository: one YAML file per organisation, one per type, generated to JSON and served
from a stable URL. It is **normative for meaning and descriptive for bytes**.

An entry carries `manufacturer`, `type`, `name`, `status` (`active` / `deprecated`), `doc_url`, and a
capability table:

| Field | Purpose |
|---|---|
| `id` | The 16-bit capability ID |
| `name` | Human label |
| `direction` | send / receive / both — for authors and diagnostics only |
| `unicast_only` | true where a group request must be ignored |
| `format` | How to decode the bytes: integer, decimal, text, enum, struct |
| `unit`, `scale` | What the number is, and its power of ten |
| `range` | Valid bounds |
| `enum` | Value labels |
| `max_hz` | For streams |
| `timestamp` | Required when the device uses the TIMESTAMP flag: the epoch and resolution of the 48-bit value |

Each product's entry defines its own capability IDs. If a manufacturer wants the same command to work across
its whole fleet, it defines the same ID with the same payload in each of its products' entries; the protocol
does not enforce that, and a device that does not implement an ID simply ignores a group-addressed frame
naming it.

A capability whose payload carries a signature defines its own key material and verification rules in its
entry. The protocol does not standardise either, and does not look inside the payload (§1).

A device MUST NOT set the TIMESTAMP flag unless its type's entry declares the epoch and resolution of the
value. The declaration is for the consumer; OGDP itself never interprets a timestamp and guarantees nothing
about a device's clock (§4.6).

Allocation: manufacturer IDs are issued by pull request — `0x0000` is the wildcard and is never allocated,
`0xFF00–0xFFFE` are reserved for unregistered devices, and `0xFFFF` is reserved, leaving 65 279 assignable.
Type IDs are the manufacturer's own, `0x0001`–`0xFFFF`, never shared between products. Capability IDs are the
manufacturer's own, except `0x0000–0x000F`, which this protocol reserves. **Nothing is ever reallocated.** A
withdrawn type is marked `deprecated` and stays addressable forever, because a saved rule or a log row that
names it must never silently point at something else.

A device whose type has no entry still works: it announces its capabilities, an engine can address it, and
nothing can be *interpreted* until someone imports its spec list. That is the intended failure mode — the
protocol does not require the registry to function.

A device operating under a controller-assigned manufacturer and type is interpreted through the controller's
mapping. The registry entry for the assigned pair may not describe the device, and the protocol offers no way
to recover the configured pair; that record belongs to the controller.

---

## 15. Conformance

Conformance is per role, and each clause is something a test can check.

A **device** conforms when it:

- emits and parses the 17-byte header with big-endian fields and the bit order of §4;
- accepts frames matching its own address by the predicate in §3, and ignores every frame that does not;
- sends `0x1` before any other frame after a boot, and `0x2` within two seconds of it or on request to
  capability `0x0000`;
- answers every `0x5` addressed to it individually with `0x6` or `0x8`; a group-addressed `0x5` is not answered,
  except capability `0x0000` (§5);
- discards a duplicate without executing it;
- implements capability `0x0000`, the address assignment capabilities `0x0001` and `0x0002`, and at least one
  capability of its own.

An **engine** conforms when it:

- builds addresses per §3 and parses the header per §4;
- handles `0x1` and `0x2` idempotently, including a repeat after a reconnect;
- implements `0x4`, `0x5`/`0x6` and `0x8`;
- retains a capability list across a disconnect;
- discards an unparseable frame silently.

A **binding** conforms when it states and honours the facts in §13 — maximum frame, ordering, reliability,
fragmentation and reassembly, and the security properties it provides — and carries the protocol name.

An optional **relay** conforms when it forwards frames without altering any header field, preserves order per
source, and never answers on a device's behalf. A relay that rewrites addresses is a proxy, not a relay, and is
out of scope.

Optional features are per message type, and the answer for an absent one is defined:

| Type | If the receiver does not implement it |
|---|---|
| `0x9` keep-alive | ignore |
| `0xB` stream open | answer `0x0B` Not implemented |
| `0xD` transfer | answer `0x0B` with the `transfer_id` as correlation |
| all others | mandatory |

A sender that opens a stream or starts a transfer therefore receives a positive indication when the feature is
absent, rather than silence. Everything else is required of every conforming implementation.

### Test vectors

Each one is a check an implementation can run without a peer. A difference in any of them is a genuine
interoperability fault.

| # | Case | Input | Expected |
|---|---|---|---|
| 1 | Parse an introduction | `11 00 00 00 00 00 00 00 00 00 01 00 01 00 01 00 05 00 00 00 01 01` | type `0x1`, destination broadcast, source `0001 0001 0001`, `boot_id` 1, `announcement_follows` 1 |
| 2 | Address matching against device `0001 0002 0003` | destinations `0001 0002 0003`, `0001 0002 0000`, `0001 0000 0000`, `0000 0000 0000`, then `0002 0002 0003` | accept, accept, accept, accept, reject |
| 3 | Announcement deduplication | a `0x2` whose payload is `00 04 00 01 00 02 00 02 00 00` | capabilities `{1, 2}`: `0x0000` ignored, duplicate removed |
| 4 | Duplicate frame | the same source and `sequence` twice inside the window | the second is discarded, nothing is executed, and an acknowledgement is repeated if one was requested |
| 5 | Sequence wrap | `sequence` 255 then 0 from one source in one boot | both accepted, the window advances across the wrap |
| 6 | Transfer CRC mismatch | an `End` whose `crc32` disagrees with the bytes received | `0x8` with `correlation` = `transfer_id`, code `0x0A`, and nothing delivered |
| 7 | Type-only destination | a frame addressed to `0000 0002 0000` | accepted by every device whose type is 2, whatever its manufacturer |
| 8 | Truncated frame | a declared length of 20 with only 12 bytes delivered | discarded silently; no error is sent |
| 9 | Duplicate inside the window | after accepting 98, 99 and 100 in order, a frame with 98 again | duplicate; discarded, not executed, re-acknowledged if requested |
| 10 | Late arrival inside the window | after accepting 100 and 102, a frame with 101 | accepted as late; not counted as new |
| 11 | Too old | after accepting up to 140, a frame with sequence 100 | discarded silently (more than 32 behind) |
| 12 | Resynchronisation | sequence 100 then 140 | both accepted; the window resets at 140; 101–139 are lost |
| 13 | Correlation reuse after timeout | correlation 7 times out, then a new request uses 7 | accepted; a late response for the old request is discarded |
| 14 | Assign manufacturer and type | `0x5` to a fully qualified address, capability `0x0001`, payload `03 FF 01 00 03` | flags 3 (both present), M=`0xFF01`, T=3; empty `0x6`; later frames use the new values |
| 15 | Assign a registered manufacturer | capability `0x0001`, payload `01 00 02` (manufacturer `0x0002`) | `0x8` code `0x04`, because the result would be outside the unregistered range; the address is unchanged |
| 16 | Release assignment | capability `0x0002`, empty payload | empty `0x6`; the device returns to its configured manufacturer and type |

---

## 16. Reserved values, in one place

| Item | Value | Meaning |
|---|---|---|
| Address | `0000 0000 0000` | Broadcast |
| Manufacturer | `0x0000` | Wildcard; never a device value |
| Manufacturer | `0xFF00–0xFFFE` | Reserved for unregistered devices |
| Manufacturer | `0xFFFF` | Reserved |
| Type | `0x0000` | Any type (requires device `0x0000`) |
| Device | `0x0000` | Any device |
| Capability | `0x0000` | Re-announce |
| Capability | `0x0001` | Assign address |
| Capability | `0x0002` | Release address |
| Capability | `0x0003–0x000F` | Reserved for the protocol |
| Capability | `0x0010–0xFFFF` | Defined by the spec list |
| Message type | `0x0` | Invalid |
| Message type | `0xF` | Extended type |
| Source | all zeros, with `SOURCE_OMITTED` | Not asserted; the binding identifies the peer |
| Flags | bits 4–7 | Reserved |
