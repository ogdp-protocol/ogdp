# OGDP - Open General Device Protocol

**Status:** specification, 2026-12-08.  This document is an introduction to and overview of OGDP; for full details, refer to the official proposal - draft-ogdp-protocol-0_1.md.

**What it is.**  A transport-independent message protocol for device data (telemetry, events, state and continuous stream) between devices and the systems that use them.  It carries identity, addressing, ordering and bytes and it **does not carry meaning**.

---

## 1. Principles

1. **A sender or receiver doesn't need to know what a capability means or how to interpret its data.**  The protocol moves bytes between addressed devices.  What a byte means is declared by the manufacturer in a separate, machine readable *spec list* and imported by whoever wants to interpret it.
2. **Technically simple.**  Simple addresses with a fixed header and basic message types.  There's no protocol or capability negotiation or handshake; address assignment is a defined configuration exchange.  An 8-bit microcontroller can parse a frame with a struct overlay.
3. **The network is treated as untrusted and unreliable.**  Frames may be lost, duplicated, reordered or forged.  Reliability stays bounded and optional, and authentication belongs to the transport binding (Sections 11 and 13).
4. **Devices carry no runtime registry dependency.**  A device's configured address is its default, reachable with no server, registry or broker; a peer may reassign the address temporarily (Section 3), and nothing is looked up at runtime.
5. **Meaning is published through spec lists.**  There's no version negotiation for payloads, and capability discovery extends only to a list of identifiers (Section 14).

---

## 2. Terms

| Term                            | Meaning                                                                                                                                |
| ------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| **Device**                      | Anything that announces capabilities and exchanges messages.                                                                           |
| **Engine**                      | A controller, referee system, game engine, farm system - anything that addresses devices.  An engine is a device with its own address. |
| **Capability**                  | One numbered way of interacting with a device: a value it reports, a command it accepts, a stream it emits.                            |
| **Spec list**                   | The manufacturer's published description of what its capabilities mean (Section 14).  Not part of the protocol.                        |
| **Registry**                    | The published list of M-ID/T-ID pairs and what each one means.                                                                         |
| **Address**                     | 48 bits: M-ID (16), T-ID (16), D-ID (16) (Section 3).                                                                                  |
| **Fully qualified address**     | An address whose M-ID, T-ID and D-ID fields are all non-zero: it names one individual device.                                          |
| **Partially qualified address** | An address with at least one zero field, used to reach a set of devices.  The all-zero address is the broadcast form.                  |
| **Frame**                       | One OGDP message: a 23-byte header and a payload.                                                                                      |
| **M-ID**                        | Manufacturer Addressing ID, 16 bits.                                                                                                   |
| **T-ID**                        | Device Type Addressing ID, 16 bits.                                                                                                    |
| **D-ID**                        | Device Serial Addressing ID, 16 bits.                                                                                                  |

---

## 3. Identifiers and addressing

```
Address (48 bits) = M-ID (16) | T-ID (16) | D-ID (16)
```

- **M-ID** - allocated through the OGDP registry (Section 14).  `0x0000` is the wildcard and is never a device's value; `0xFF00–0xFFFE` are permanently reserved for unregistered devices; `0xFFFF` is reserved.
- **T-ID** - the manufacturer's product number, shared by every unit of that product.  `0x0000` is the wildcard.
- **D-ID** - the unit's serial within the product.  `0x0000` is the wildcard.

**A device never uses `0x0000` in any field.**  Its M-ID, T-ID and D-ID are all non-zero.  In a destination, `0x0000` means "any" and it NEVER identifies a specific device.

A zero field is a wildcard, so one destination can reach one device, a product, a manufacturer, a product across manufacturers or everything.  An address with no zero fields is a **fully qualified address** and identifies one device; any address with a zero field is a **partially qualified address** and identifies a set:

| Address          | Reaches                                          |
| ---------------- | ------------------------------------------------ |
| `0000 0000 0000` | every device - broadcast                         |
| `MMMM 0000 0000` | every device with M-ID `MMMM`                    |
| `0000 TTTT 0000` | every device with T-ID `TTTT`, whatever its M-ID |
| `MMMM TTTT 0000` | every device with M-ID `MMMM` and T-ID `TTTT`    |
| `MMMM TTTT DDDD` | one device                                       |

Two shapes are invalid as destinations as they would match by coincidence rather than intent:
1) a T-ID wildcard requires a D-ID wildcard (`T = 0` implies `D = 0`)
2) an M-ID wildcard requires a D-ID wildcard (`M = 0` implies `D = 0`).

The type-only form `0000 TTTT 0000` is deliberate - it identifies a device even after its M-ID changes.  Targeting by T-ID alone is a 'wider' reach than targeting by M-ID and T-ID, so choosing between them is the implementor's call.  A device that sees a destination of an invalid shape discards the frame.

### **Matching.**
A frame addressed to `A` is accepted by a device whose own address is `D` when every field of the destination is either zero or equal to the device's:

```
(A.M == 0 or A.M == D.M) and (A.T == 0 or A.T == D.T) and (A.D == 0 or A.D == D.D)
```

**Because a device NEVER has a zero ID field, the all-zero destination reaches every device.**

A device knows its configured numbers from firmware or local configuration and an engine uses the addresses it needs.  A peer may temporarily reassign the M-ID and T-ID (Section 3, Controller-assigned addresses), but nothing registers a device with a server and there is no registry consultation at runtime.

#### **Registered devices.**
Allocation is administrative, not operational - an M-ID can be assigned and entered into the OGDP registry so that addresses stay unique.  A registered M-ID MUST be within `0x0001–0xFEFF`.

**Nothing in the protocol consults the registry at runtime**.  A device knows its own address from firmware while an engine uses the addresses it's been given.  Two participants communicate with no registry access or lookup, and allocation is a product-code and manufacturing decision.

#### **Unregistered devices.**
A device with no registry allocation MUST use a value within `0xFF00–0xFFFE`.  Those 255 values are reserved permanently: they are NEVER allocated to a manufacturer, which prevents an unregistered address from colliding with a registered one.  An unregistered device also:

* Chooses its T-ID from `0x0001–0xFFFF` however the manufacturer prefers.  Nothing allocates the value and nothing in the protocol inspects it.

* Chooses its D-ID the same way, from `0x0001–0xFFFF`.  Uniqueness within a product is the manufacturer's own business and nothing enforces it.

* Accepts that its address is a claim rather than an allocation: two unregistered devices may share a fully qualified address, the protocol can't detect it and a collision is resolved by the operator changing one address

* MUST NOT be described as **OGDP Compliant** (below).

An unregistered device announces, is addressed, streams and transfers under the same rules.

A device with a registered M-ID may use any T-ID from `0x0001` to `0xFFFF` because the M-ID prefix makes it unique across manufacturers.

#### **OGDP Compliant.**
A product is **OGDP Compliant** when its `(M-ID, T-ID)` "pair" is entered in the OGDP registry (Section 14).  An entry IS the grant of compliance: admission to the registry is granted for a pair only on evidence that the product conforms (Section 15).

A device using an unregistered M-ID from `0xFF00–0xFFFE` and any product whose pair isn't in the registry may not use the claim in product markings, packaging, advertising, documentation or a spec list - even if it conforms fully.

Describing a device as *implementing OGDP*, as *speaking OGDP* or as *an OGDP device* is a statement about behaviour, not the claim, and remains free of permission; nothing here grants a trademark licence beyond that descriptive use.  The claim follows the configured pair, not the address in force, so a registered product temporarily reassigned into the unregistered range (below) keeps its claim (assignment changes addressing only).

#### **Controller-assigned addresses.**
Any OGDP controller MAY request a change of M-ID and T-ID values for the duration of one boot.  The D-ID never changes.

- The device uses its configured M-ID and T-ID unless a controller assigns others.

- A peer assigns by sending a fully qualified request to capability `0x0001` (Section 7), naming an M-ID, a T-ID, or both.  "Controller" is the deployment role that usually performs the assignment; the protocol grants it no authority.

- Every value assigned MUST come from the **unregistered range**: M-ID `0xFF00–0xFFFE`, T-ID `0x0001–0xFFFF`.  A request that would leave the device outside that range is refused with error `0x04` and nothing changes.  That includes a request that omits the M-ID while the device's current M-ID is registered, since the result would be a registered address.

- Any device supports this, whether its configured M-ID is registered or already in the unregistered range.  Inside that range an assigned device is indistinguishable from one that was never registered; the controller's mapping is the only record of which is which.

- The assignment takes effect for every frame after the response.  The device uses the assigned M-ID and T-ID in its **source** address and other participants MUST use the assigned values when addressing it in the **destination** field.

- An assigned address is volatile.  It remains effective until the device next enters Boot (Section 6), until capability `0x0002` releases it or until another assignment replaces it.  Entering Boot restores the configured M-ID and T-ID.

- Assignment changes addressing only.  It does not alter the device's underlying M-ID, T-ID or capabilities and it doesn't reset its `boot_id` or its sequence.

- A partially qualified request naming `0x0001` or `0x0002` is ignored, like every other group-addressed request: one assignment must name one device.

- After the new values take effect the device SHOULD send `0x1` and then `0x2` from the new address, keeping the same `boot_id`, so that peers can learn its capabilities.  A peer treats the new address as a new peer identity: its duplicate window and correlation table start empty, while the device's sequence continues.

- OGDP neither authenticates nor authorises assignment.  A deployment that needs either obtains it from an appropriate transport mechanism (Section 11).

- Two devices may be assigned the same address; the protocol can't detect it, and avoiding it is the controller's responsibility.

An address names a device; a capability identifier names something that device offers - a value it reports, a command it accepts or a stream it emits.  Section 7 defines the identifier space and the block the protocol reserves, and Section 14 describes how a spec list records what each identifier means.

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
17      6     Timestamp               (meaningful only with TIMESTAMP)
23      n     Payload
```

**The header is 23 bytes, always.**  Every field has one offset and one meaning, so a receiver parses it without branching and a struct overlay is exact.  The timestamp is six bytes at offset 17 whether or not the sender has one, so the payload always begins at offset 23.  The `TIMESTAMP` flag says whether those six bytes carry a time (which keeps zero available as time zero); when the flag is clear the field MUST be zeros.

**Byte order.**  Every multi-byte integer is big-endian (most significant byte first) at every layer - addresses, lengths, timestamps, identifiers, sequence-related fields and the CRC32.  An address is a 48-bit word whose six bytes are, in order, M-ID-high, M-ID-low, T-ID-high, T-ID-low, D-ID-high, D-ID-low.

**Bit order.**  Bits are numbered from the least significant bit of each octet, so flag bit 0 is mask `0x01`.  In the first octet the version occupies bits 7-4 and the message type occupies bits 3-0.

**Version** is 4 bits, value `1` for this document.  A frame claiming another version is not a version 1 frame.  What a receiver does with it is its own decision - discard it, log it or try to parse it anyway, at its own risk.  OGDP sets no behaviour here, and no error can be answered in any case, because an unknown layout does not locate a correlation.

The field exists so that an incompatible change is recognised rather than misparsed.  Compatible additions - a new capability, a new use of a capability range, a new extended message type - never change it.  There is no version negotiation: a sender emits one version and a receiver decides for itself what to do with a version it doesn't understand.  A future incompatible version is a different protocol name on the binding, not a higher number in this field carrying different semantics.

**Message type** is 4 bits:

| Value       | Meaning                                              |
| ----------- | ---------------------------------------------------- |
| `0x0`       | Invalid; discard                                     |
| `0x1`–`0xD` | Defined in Section 5                                 |
| `0xE`       | Reserved                                             |
| `0xF`       | Extended: the first payload byte is the message type |

**Extended types.**  `0xF` means the first payload byte is the message type.  Values are allocated by this specification when the fourteen direct types are exhausted - never by vendors - and a receiver that doesn't recognise one discards the frame.  `0x00` is invalid.  The escape exists so the type field never has to widen.  Allocating them here is deliberate: a manufacturer that needs a new operation defines a capability, not a message type.  Message types are the protocol's 'verbs' while capabilities are the device's 'nouns'.

**Flags.**

| Bit | Mask   | Name             | Meaning                                                    |
| --- | ------ | ---------------- | ---------------------------------------------------------- |
| 0   | `0x01` | `ACK_REQ`        | Wants an `0x7` acknowledgement for this frame              |
| 1   | `0x02` | `SOURCE_OMITTED` | The source field is zeros; the binding identifies the peer |
| 2   | `0x04` | `HISTORICAL`     | Recorded data, not a live reading (Section 9)              |
| 3   | `0x08` | `TIMESTAMP`      | The six timestamp bytes carry a time                       |
| 4–7 | -      | -                | Reserved: zero on send, ignored on receive                 |

**Source.**  The field is six bytes in every frame.  When `SOURCE_OMITTED` is set the sender MUST transmit zeros in it and a receiver MUST NOT read it as an address - the peer is whatever the binding says it is.  When the flag is clear the source MUST NOT be all zeros because no device has the all-zero address (Section 3).  A binding that already knows the peer can therefore leave the redundant identity out without any change to the frame layout.

A relay, proxy, gateway or any component that carries more than one device over a single association MUST NOT set `SOURCE_OMITTED`: the source field is the only identity that survives multiplexing, and omitting it makes two devices indistinguishable to the receiver.  Omitting the source is safe only where the binding provides a one-to-one association.

**An Introduction MUST carry a source address.**  `SOURCE_OMITTED` MUST NOT be used with `0x1`: the source is what tells a receiver which device - and therefore which spec list - the announcement belongs to.

**Sequence** is 8 bits, one counter per destination address and one for broadcast, wrapping at 256.  It is a recent-window filter for duplicates and loss; it is neither an ordering authority nor a replay defence (Section 10).

**Length** counts payload bytes only, excluding the 23-byte header.  It makes a frame self-delimiting when a binding carries it across several transport units (Section 13).  The field allows a payload of up to 65,535 bytes, so the largest legal frame is 65,558 bytes (23 header + 65,535 payload).

Two failure cases (deliberately different):

- **Truncated** - The frame ends before `length` bytes have arrived, and the receiver discards it silently.  A partial frame is precisely the case where the source and correlation may be among the corrupted bytes, so there is nothing trustworthy to answer.
- **Malformed** - The frame is complete but internally inconsistent (a length shorter than the fixed fields the message type requires, or a transfer phase outside its range).  The receiver answers `0x8` code `0x01` when the frame is a `0x5`, `0xB` or `0xD` whose correlation survived and discards otherwise.

**Timestamp** is the last six bytes of the header, a 48-bit unsigned value, always at offset 17.  The `TIMESTAMP` flag decides what it means: when set, the field is a timestamp and may legitimately be zero; when clear, it MUST be zeros on send and is ignored on receive.  OGDP assigns the value no epoch, unit and meaning - the spec list for the device's type MUST define the epoch and unit and MAY define a resolution; a device MUST NOT set the flag unless its type's entry does.  OGDP makes no guarantee about clock accuracy, synchronisation, monotonicity or comparability between devices, and a receiver MUST treat the value as the device's own statement rather than as an ordering authority.  A device without a clock clears the flag and sends zeros - the receiver then stamps arrival.  Historical records SHOULD carry a timestamp when the spec list defines one.

---

## 5. Message types

| Value | Name                    | Direction     | Payload                                                    |
| ----- | ----------------------- | ------------- | ---------------------------------------------------------- |
| `0x1` | Introduction            | device -> all | `boot_id u32`, `announcement_follows u8`                   |
| `0x2` | Capability announcement | device -> all | `count u16`, then `count × capability_id u16`              |
| `0x3` | Capability update       | device -> all | as `0x2` and **replaces** the previous list                |
| `0x4` | Data / event            | either        | `capability_id u16`, then opaque bytes                     |
| `0x5` | Request / command       | either        | `capability_id u16`, `correlation u16`, then opaque bytes  |
| `0x6` | Response                | either        | `correlation u16`, then opaque bytes                       |
| `0x7` | Acknowledgement         | either        | `acked_sequence u8`                                        |
| `0x8` | Error                   | either        | `correlation u16`, `code u8`                               |
| `0x9` | Keep-alive              | either        | empty                                                      |
| `0xA` | Unavailable             | device -> all | `reason u8`                                                |
| `0xB` | Stream open             | either        | `capability_id u16`, `correlation u16`, `rate_hz u16`      |
| `0xC` | Stream close            | either        | `capability_id u16`, `reason u8`                           |
| `0xD` | Transfer                | either        | `transfer_id u16`, `phase u8`, then phase data (Section 9) |
| `0xE` | -                       | -             | Reserved                                                   |

### **Payload validation.**
Every type has a minimum payload length, and a frame shorter than its minimum is malformed and answered with `0x01` where a correlation survives (Section 4).  Types that carry a count, a phase or a length validate it before parsing the rest:
* A capability count must equal `(length − 2) / 2`.
* A transfer phase must be one of 0–3.
* A fixed-field type must have room for those fields.

A receiver MUST NOT read beyond the declared payload length and MUST NOT allocate a buffer larger than the binding's maximum frame before that frame has arrived (Section 4, Section 13).

**Direction is a property of the message, not of the capability.**  Whether a capability is something you command, something you receive, or both, is the spec list's business.  The message type says what the frame is doing.

**Group-addressed commands are legal and expected.**  A `0x5` addressed to an M-ID, a T-ID, or every device is accepted by every matching device.  "All devices of type `MMMM/TTTT` go to mode X" is one frame.

- `ACK_REQ` MUST NOT be set on a group-addressed frame.  Receivers ignore it if it is set, so a group command can't produce an acknowledgement storm.
- A device that cannot apply a group command to itself - wrong state, capability unavailable or a capability it does not implement - silently skips it and may log locally.  It doesn't answer because one error per device is just noise; an engine that needs per-device confirmation addresses the devices individually.
- A capability MAY be declared **unicast-only** in the spec list.  A device MUST then ignore a group-addressed Request naming it, silently, for the same reason: group requests produce no replies.  An individually addressed Request is answered normally.  This is the manufacturer's judgement: "set Mode X" is group-safe, "Set Mode Y" isn't.

**Broadcast from a device** is limited to `0x1`, `0x2`, `0x3` and `0xA` - lifecycle only.  Every other frame a device sends must name at least an M-ID and T-ID, or a D-ID.  An engine may broadcast anything.

### **Replies.**
A message type either expects an answer or it doesn't - that is part of the type:

| Type                    | Answer                                                                                               |
| ----------------------- | ---------------------------------------------------------------------------------------------------- |
| `0x5` request / command | `0x6` or `0x8` - unless group-addressed, or naming capability `0x0000`, which is answered with `0x2` |
| `0xB` stream open       | `0x6` carrying the accepted rate, or `0x8`                                                           |
| `0xD` transfer          | `0x6` when `End` completes it; a failure is reported with `0x8` when it is detected                  |
| every other type        | none                                                                                                 |

An acknowledgement (`0x7`) is **not** an answer.  It confirms that a frame arrived (Section 10) and says nothing about whether a request was accepted or its payload was valid.

### **Correlation.**
A `0x5` carries a requester-chosen 16-bit `correlation`, unique among that requester's in-flight requests; `0x6` and `0x8` echo it.  Several requests may be outstanding at once.  See Section 10 for the full rules.

### **Group-addressed replies.**
Nobody answers a group-addressed `0x5`, because one reply per device is a storm and most group commands need no confirmation.

The single exception is capability `0x0000` - its announcement is sent **unicast to the requester**, or, where `SOURCE_OMITTED` is set, over the binding that identifies it (that is how one broadcast discovers a whole network without producing one broadcast per device).  Responses to a group-addressed request are never sent to the group.  Stream Open, Stream Close and Transfer are not group-addressed at all - each requires a fully qualified address, and a group-addressed frame of those types is ignored.

### **Keep-alive.**
`0x9` exists because a shared medium has no connection state to observe - on a radio or a datagram binding, silence is the only signal that a device has gone and there is no link layer to report it.  On a connection-oriented binding it is unnecessary and a receiver MAY ignore it.  The interval is the binding's, not the protocol's.

---

## 6. Lifecycle

1. **Boot.**  The device starts with its configured M-ID and T-ID, all sequence counters at zero and a new `boot_id`.  Any assignment made in a previous boot is gone.
2. **Transport** - the binding establishes a link or provides a shared medium.
3. **Introduction** (`0x1`).  Two fields:
   - `boot_id` - 32 bits, different on every boot, ideally random.  It is what distinguishes a reboot, which also resets every sequence counter, from a duplicate frame.
   - `announcement_follows` - `1`: an announcement will follow within two seconds.  `0`: it will not.  Any other value MUST be treated as `1`.  A receiver that has not seen one within that window MAY ask through capability `0x0000`.

   The Introduction carries no time of its own.  A timestamp is meaningful only when the `TIMESTAMP` flag is set and the device's spec list defines it (Section 4, Timestamp) - OGDP never interprets it.

4. **Capability announcement** (`0x2`) - the capability ID list.
5. **Registration** - the engine records the device.  This is entirely the engine's business - no device needs to track another, and nothing in the handshake requires the device to know it has been registered.
6. **Operation** - `0x4` data, `0x5`/`0x6` request and response, `0xB`/`0xC` streams, `0xD` transfers, `0x3` when capabilities change.
7. **Absence** - `0x9` keep-alive at the binding's interval, `0xA` on deliberate departure.  Silence beyond the binding's timeout means unavailable, which is **not** the same as a state of zero.  Streams held by an unavailable device are closed by the engine.
8. **Reconnection.**  A device that reconnects sends `0x1` and then `0x2`, or `0x3` if its capabilities changed while it was away.  An engine **retains** the capability list across a disconnect, because a lost link isn't a capability change - it closes streams and marks values stale but doesn't forget the device until the binding or the operator says so.  A different `boot_id` means the device rebooted - the engine resets its sequence and duplicate state for that source and expects a fresh announcement.

**A missed announcement.**  On a lossy medium a receiver may see Data or Requests from a device whose announcement never arrived.  The absence of a capability list is not an empty list: the receiver MUST NOT interpret Data and MUST answer a Request naming a capability it has no list for with `0x03`.  It SHOULD request an announcement through capability `0x0000`, and until one arrives it may log the Data as uninterpreted while treating the peer as addressable but opaque.

**There is no handshake.**  Nothing above requires an acknowledgement, a registration step or an engine to be present.  A device announces, operates and is forgotten when it stops; an engine that never sees `0x1` still works with the devices it already knows.  Introduction and announcement are informational - they tell, they don't negotiate and are safe to repeat.

---

## 7. Capabilities

A capability identifier is a 16-bit number.  The spec list for a device's `(M-ID, T-ID)` pair gives it meaning, so one identifier may describe different things on different products; `0x0000–0x000F` stay reserved for the protocol and `0x0010–0xFFFF` belong to manufacturers.

Identifiers apply regardless of the address form that carries them.  A command sent to `MMMM 0000 0000` reaches every device that maker sells, with each device reading the capability through its own type's spec list; a device lacking the capability ignores the frame.  An individually addressed request naming an unknown capability is answered `0x03`.

**The reserved block.**  The `0x0000–0x000F` range holds every capability the protocol itself defines:

| ID              | Name            | Behaviour                                                                   |
| --------------- | --------------- | --------------------------------------------------------------------------- |
| `0x0000`        | Re-announce     | A `0x5` request asks the device to announce its capabilities with a `0x2`.  |
| `0x0001`        | Assign address  | Sets the M-ID, the T-ID or both for the duration of one boot.               |
| `0x0002`        | Release address | Restores the configured M-ID and T-ID.                                      |
| `0x0003–0x000F` | Reserved        | Held for future protocol capabilities; a manufacturer MUST NOT define them. |

`0x0000`, `0x0001` and `0x0002` are implicit on every device.  A device need not list them in an announcement and a receiver MUST treat them as implemented whether or not they appear; listing them is harmless.

**`0x0000` - Re-announce.**  A `0x5` request to it with an empty payload means **"re-announce your capabilities"**, answered with `0x2`.  That is how an engine that joins a network later enumerates it.  It may be group-addressed so one broadcast discovers a whole network, and it is implicit on every device.  A `0x4` naming it is ignored.  The request payload is an optional 16-bit maximum delay in milliseconds - a device waits a random interval in `[0, max]` before announcing, which spreads a discovery storm across time.  An empty payload means no delay.

- **`0x0001` - Assign address.**  Request payload: one flags octet then a 16-bit value for each bit set.  Bit 0 means an M-ID follows, bit 1 a T-ID follows.  Bits 2–7 are reserved and MUST be zero.  The payload is therefore exactly 3 octets when one bit is set and 5 when both are - any other length, or any reserved bit set, is answered `0x04`.  Each value MUST be non-zero and from the unregistered range of Section 3.  A successful assignment is answered with an empty `0x6` sent to the **old** address; the new values apply to every frame after that response (Section 3).
- **`0x0002` - Release address.**  Empty request payload.  The device returns to its configured M-ID and T-ID and answers with an empty `0x6` sent to its current address.

Any peer may send `0x0001` and `0x0002`.  A controller is simply the party that usually performs the assignment in a deployment; the protocol gives it no special authority.

`0x3` replaces the list wholesale.  A delta would need version numbers, which the protocol otherwise avoids, while a device's capability set changes rarely.

**Nothing about meaning is on the wire.**  A capability travels as an identifier and its bytes.  Names, units, scales, ranges, labels, defaults, direction and payload format live in the spec list (Section 14), which also settles whether a payload carries a temperature, a position or a signature.  The protocol never inspects a payload: routing, validation and authorisation rest on the identifier and the message type.

An announcement is processed as follows:

- A receiver MUST deduplicate IDs.  `0x0000` in a list MUST be ignored, because it is implicit.
- **Length must match the count.**  A `0x2` or `0x3` whose payload isn't exactly `2 + 2 × count` is malformed and discarded silently, because an Announcement carries no correlation to answer with (Section 12).  A count of zero is valid and means the device currently exposes no capabilities.
- A capability absent from a later announcement is **removed**.  Any stream open on it is closed by both sides and an outstanding Request naming it is answered with `0x08` Not available (or abandoned by the requester).  A Response or Data frame naming it is discarded and the engine discards values it held for it.  The device itself is not reset and its other capabilities continue.
- A receiver MUST retain IDs it doesn't recognise.  They stay addressable even when nothing can interpret them; interpretation needs the spec list, not recognition.
- An announcement received while the previous one is still being processed replaces it; the later one wins.

An unknown capability ID in a `0x4` is ignored; in a `0x5` it is answered with error `0x03`.

---

## 8. Streams

A stream is a continuous flow of `0x4` frames for one capability and it exists only between `0xB` and `0xC`.  `0xB` and `0xC` MUST name a fully qualified address: a stream belongs to one device and a group-addressed stream request is ignored.

- **One stream per capability.**  The capability ID is the stream's identity; two concurrent streams of one capability are not expressible, and there is no need for them.
- **Opening is a request.**  `0xB` carries `capability_id`, `correlation` and `rate_hz`.  The receiver answers `0x6` carrying the rate it will actually deliver (`rate_hz u16`), or `0x8` code `0x08` if it can't stream that capability now.  It may accept a lower rate than asked; it must not accept a higher one than the capability declares.
- **`rate_hz` is a rate, not a schedule.**  `0` asks for "as fast as the capability declares".  A sender may deliver slower than it promised - a stream is best effort - and the receiver measures what arrives.
- **Opening an open stream renegotiates.**  `0xB` for a capability already streaming isn't an error: it sets a new rate and is answered like a first open.  No close, no teardown and no samples are lost beyond those already in flight.
- **Closing is `0xC`.**  Either side may close at any time, with a reason byte.  A close for a capability that isn't streaming is ignored.  Simultaneous closes are harmless: the second is a no-op.
- **Failure closes it.**  A device that can no longer serve a stream sends `0xC` with reason `0x02`; an engine that receives nothing for three expected intervals treats it as closed.  Either side may reopen.
- **Data before the answer is not stream data.**  A `0x4` for a capability is stream data only while that receiver has the stream open.  Before the answer and after a close it is an ordinary event for that capability and is handled as one.  This is why `0x4` doesn't carry a stream identifier - whether it's stream data is decided by the receiver's stream table, not the frame.
- **Stream data is best effort.**  Frames may be lost and are not retransmitted; `sequence` shows the gaps - the binding's ordering applies and there is no flow control beyond the binding's.  A capability whose values must arrive reliably is read with `0x5` or delivered in bulk with `0xD`.

---

## 9. Historical data and transfers

There are two mechanisms for two different requirements.

**A single recorded value** is a `0x4` with the `HISTORICAL` flag set and a timestamp.  The flag means "this is recorded data, not the present": a consumer MUST NOT treat such a frame as a current reading and MUST NOT act on it as though it were current.  It is appended to a log with its own time and may be evaluated later.

**A backlog** is a `0xD` transfer, which frames a set of records so a receiver can tell a complete dump from a partial one.  `0xD` MUST name a fully qualified address - a group-addressed transfer is ignored.

| Phase     | Payload after `transfer_id u16`, `phase u8` |
| --------- | ------------------------------------------- |
| `0` Begin | `capability_id u16`, `count u32`            |
| `1` Data  | `index u32`, then bytes                     |
| `2` End   | `count u32`, `crc32 u32`                    |
| `3` Abort | `reason u8`                                 |

**What the numbers mean.**
`index` is a **byte offset** into the transfer's data, counting from `0` at the first byte of the first data chunk.  `count` is the **total number of data bytes**, not a number of records.  The bytes are an opaque stream - records live inside it and are defined by the spec list.  `transfer_id` is chosen by the sender, is 16 bits and is unique among that sender's in-flight transfers.  It may also be reused once a transfer has ended.

**Ordering and gaps.**  Data chunks MUST be sent in increasing `index` order.  A receiver MAY buffer a chunk that arrives early; it MUST fail the transfer if a gap remains at the end or if a chunk conflicts with bytes it has already accepted at the same offset.  A chunk that duplicates bytes already received, byte for byte, is ignored.  A chunk that overlaps accepted bytes with identical content is accepted and only the new bytes are kept; an overlap whose content differs fails the transfer because the sender has sent two versions of the same byte.

**Completion is atomic.**  A transfer is complete only when `End` arrives with a `count` equal to the bytes received and a matching `crc32`.  Until then the receiver holds the bytes and delivers nothing - a partial backlog must not appear as half a history.  On success the receiver answers with an empty `0x6` whose `correlation` is the `transfer_id` and only then are the records delivered, in one operation.  That response tells the sender it may discard its copy.

**Failure and resume.**  A receiver that detects a gap, a count mismatch or a CRC mismatch answers `0x8` with the `transfer_id` as `correlation`, code `0x0A` and a 32-bit `first_missing_offset`.  The sender resumes from that offset under the same `transfer_id` and sends a new `End`; the receiver keeps what it already holds so only the gap is retransmitted.  An offset of `0` means "start again" and a receiver that can't resume sends `0`.  A sender that prefers to restart uses a new `transfer_id`.  Either side may send `Abort` (phase `3`) at any time and the receiver discards everything held.

**CRC32.**  IEEE 802.3 / zlib: polynomial `0x04C11DB7`, reflected form `0xEDB88320`, initial value `0xFFFFFFFF`, input and output reflected, final XOR `0xFFFFFFFF`.  The 32-bit result is transmitted big-endian like every other integer.  The CRC-32 of the nine ASCII octets `123456789` is `0xCBF43926`; an implementation that does not produce that value has the wrong variant.

**Size and concurrency.**  The protocol maximum is 16 MiB per transfer.  A receiver MUST refuse a Begin whose `count` exceeds its limit with error `0x0C` and MUST NOT allocate `count` bytes up front - data is buffered as it arrives and the only guaranteed allocation is one maximum-size frame.  At most one transfer may be in flight per sender and capability; a second Begin while one is active is refused with `0x06` Busy.

A receiver MUST also bound the total memory it commits to transfers across all peers and capabilities and refuse a Begin with `0x0C` when that bound would be exceeded.  32 MiB is a sensible default; an implementation that chooses another value MUST document it.

**Timeouts and cleanup.**  A transfer with no Data for 30 seconds is abandoned by the receiver, which discards everything held and MAY send `0x0A` with offset `0`.  If an `End` goes unanswered the sender MAY resend it once after the same interval; the receiver answers again because `End` is idempotent.  The buffer is freed on completion, abort and timeout.  A transfer that has been abandoned for a further 30 seconds is forgotten entirely.

**Transfer identifiers.**  An identifier MUST NOT be reused while its transfer is active.  After completion, abort or timeout it MAY be reused.  A receiver that has forgotten the transfer treats the identifier as new.

**CRC is not security.**  The CRC detects accidental corruption and truncation.  CRC is not a signature and doesn't authenticate the sender - anyone who can inject frames can recompute it.  Authentication and integrity against an adversary are left to the binding / transport mechanism (Section 11).

**Historical by definition.**  Every record delivered by a transfer is recorded data - a consumer MUST NOT treat it as a current reading and MUST NOT act on it as if it were current, whether or not the frames carried the `HISTORICAL` flag.  The device's timestamp states when the record happened - the consumer can record when it arrived and must not treat the device's clock as trusted ordering.

**Not a stream.**  There is no rate or credit.  Chunks may be acknowledged individually if the sender sets `ACK_REQ`, but the `End` response is what decides whether the transfer succeeded.

---

## 10. Ordering, acknowledgement, duplicates & correlation

### **Sequence.**
8 bits, one counter **per destination address**, plus one for the broadcast address.  Each starts at `0` on boot and increments per frame sent to that destination, wrapping 255 -> 0.  A single global counter cannot work on a shared medium - a sender addressing many devices would produce jumps that a receiver can't distinguish from a wrap and legitimate frames would be classified as old.

A reconnection within the same boot continues the counters.  A reboot resets all of them to zero and `boot_id` makes it distinguishable.  At 50 Hz a wrap is five seconds and at 200 Hz 1.3 seconds, so the sequence is a filter, not a guarantee.

A receiver keeps one window per source for unicast frames addressed to it and one per source for broadcast frames.  The two are separate streams even when one sender produces both.

### **Peer identity.**
A peer is identified by its source address, unless `SOURCE_OMITTED` is used.  In that case, its identity is determined by the binding association (the connection, link or characteristic handle), which MUST remain stable for the lifetime of the association.

Duplicate windows and correlation tables are keyed by this association identity.  Consequently, two separate associations represent two distinct peers, even when both omit the source address.

`SOURCE_OMITTED` MUST NOT be used where the binding cannot provide a stable association identity.

### **Boot identity.**
`boot_id` is only present in the Introduction and no other frame carries it.  A receiver stores the most recent `boot_id` per source and that stored value is what the window logic below assumes.

An Introduction whose `boot_id` differs from the stored one resets every window for that source before any other frame is judged.

A peer whose first frames arrive before its Introduction is accepted with the boot id unknown; the first Introduction then adopts that id without resetting the window.  If the Introduction after a reboot is lost, the first frames of the new boot may be discarded as too old until a resynchronising frame is accepted - the window recovers and the stale id is replaced at the next Introduction.

### **Duplicate detection.**
A receiver keeps one window per stream, as defined above.  State is two values: `hi`, the sequence one past the highest accepted and `seen`, a 32-bit map in which bit *i* means `(hi − 1 − i) mod 256` was accepted.  For a frame with sequence `S`:

```
if no window exists yet:
    hi = (S + 1) mod 256; seen = 1; accept; done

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

A **duplicate** is discarded without executing anything - a repeated command must never fire twice.  If it carried `ACK_REQ` and the original was acknowledged, the receiver SHOULD acknowledge it again because a lost acknowledgement is the usual reason a duplicate exists.  A frame **behind by more than the window** is discarded silently - it is too old to be useful and may be a replay.  A frame **ahead by 32 or more** is accepted and the window resynchronises because the alternative is to lose a source for the rest of its boot.

### **Acknowledgement.**
`0x7` confirms that a frame arrived and its header parsed.  It says nothing about the payload and whether a request was accepted - that is what `0x6` and `0x8` are for - it carries the acknowledged `sequence` and no other state.  A sender SHOULD NOT request one on a binding that already delivers reliably (TCP, WebSocket, BLE indications etc.).  A receiver MUST answer `ACK_REQ` unless the binding's flow control prevents it, in which case the sender treats the frame as lost.

An acknowledgement names one sequence.  At most 32 frames are in flight to one destination so no two share a sequence.  The sender matches the acknowledgement to the single outstanding frame with that value and ignores one that matches none.  An acknowledgement never covers more than one frame and a wrapped sequence can't be confused while the window is smaller than 256.

### **Retransmission.**
A retransmission is the same frame again - the same `sequence`, `correlation` and payload (and the same timestamp when the `TIMESTAMP` flag is set).  At most one retransmission is permitted after a binding-defined timeout - about twice the expected round trip - 200 ms on a wired or Wi-Fi link and a second or more on radio.  On exhaustion the sender treats the frame as unacknowledged and tells its own application.  It MUST NOT keep trying.  Reliability is bounded by design, which is why the sequence isn't a replay defence.

### **Correlation.**
A `0x5` carries a requester-chosen 16-bit `correlation`.  It is unique among that requester's in-flight requests to that destination; the same value may be used towards a different peer.  A `0x6` or `0x8` is matched to the outstanding request by the pair (peer identity, `correlation`) - the request it answers is already known from the pair, so a response doesn't need a capability identifier.

- **Simultaneous requests** are independent.  A requester may have up to 65,535 outstanding to one peer with each carrying its own correlation.
- **Out-of-order responses** are normal and are matched by correlation, not by arrival order.
- **Timeout** is the requester's choice and not a protocol timer.  On timeout the requester discards the entry and MAY reuse the value.  A response that arrives afterwards matches no outstanding request and MUST be discarded silently.
- **Reuse** of a value while its request is outstanding is forbidden; after completion or timeout it is free.
- **Reboot or lost connectivity** clears the table.  A requester MUST discard every outstanding entry when a source's `boot_id` changes or the binding reports a disconnect and MAY restart its numbering at zero (because the peer doesn't keep per-request state between frames).
- **A Response for an unknown correlation is discarded silently**, not answered with an Error - one error would generate another and a late response isn't a fault.

### **Group addresses.**
`ACK_REQ` MUST NOT be set on a group-addressed frame and receivers ignore it if it is.  A group-addressed `0x5` is answered by nobody except capability `0x0000` whose announcement goes unicast to the requester (Section 5).  Group commands therefore produce no replies, by design.

### **Ordering.**
The binding's: TCP and WebSocket preserve it but a mechanism like LoRa may not.  A receiver that needs order buffers by `sequence`.

### **Replay.**
Not a protocol decision by design - replay protection belongs to the binding's authentication.  A binding that can't authenticate its peer may be unsuitable for commands (Section 11) and an engine that needs a defensible record may keep its own log.

---

## 11. Security

Like Replay, Security is a property of the **binding** by design.  OGDP negotiates none of it and carries no signature of its own.

**Four different things, often confused.**  A binding decides which of them it provides:

| Property            | What's being asked                 | Provided by                                               |
| ------------------- | ---------------------------------- | --------------------------------------------------------- |
| **Integrity**       | Were the bytes changed in transit? | The binding's checksum or AEAD                            |
| **Authentication**  | Which peer sent this, really?      | The binding's pairing, TLS certificate, or pre-shared key |
| **Confidentiality** | Can anyone else read it?           | The binding's encryption                                  |
| **Authorisation**   | Is this peer *allowed* to do that? | The device, by its own implementation; OGDP defines none  |

**A binding should state what it provides.**  This protocol cannot detect that a medium is unauthenticated, nor tell whether a peer is entitled to a capability, so a binding's own documentation is the only place a reader can learn what it does and does not guarantee.  Nothing in the protocol depends on the answer.

### **Guidance.**
The following are consequences of the above, not mechanisms OGDP implements.

- **An unauthenticated binding may be unsuitable for commands.**  The device cannot tell a command sent by a legitimate peer from one injected by anyone else.  Implementations MAY require an authenticated binding before accepting commands, deciding for themselves which capabilities that covers.  They SHOULD document the requirement.  This is a deployment decision and the protocol has no way to enforce it.
- **`SOURCE_OMITTED` needs identity from somewhere.**  The field is zeros so the peer is whatever the binding says it is.  `SOURCE_OMITTED` MUST NOT be used on a transport that can't identify the peer (Section 13).  This is the only place the protocol requires a property of the transport: with no source field there is no identity at all, so nothing in the frame can be attributed to any device.  Anywhere else, the binding is the implementer's choice.
- **Group-addressed commands amplify any weakness.**  One injected frame can change a whole class of devices.  Whether a deployment authenticates its binding - and how - is its own decision and outside OGDP's scope.  The unicast-only declaration exists for capabilities that are unsafe even when the transport is authenticated.
- **Authentication is not permission.**  A peer's identity says nothing about which capabilities it may use.  Neither does anything the transport guarantees about it.  OGDP has no permission model - what a device allows is its implementer's decision.
- **Address assignment is not authenticated by OGDP.**  Any peer on the binding can issue `0x0001` or `0x0002` unless the implementation or the binding prevents it.  A deployment that needs that protection gets it from the binding or from a manufacturer mechanism; OGDP neither provides nor checks it.
- **There is no signature in the frame, deliberately.**  A signature costs 64 bytes on every signed frame - a key per unit and a distribution problem the registry would have to solve.  And it still wouldn't prove that someone acted, that the unit had not been cloned or that the frame was sent only once.  The binding is where authentication belongs, independent of OGDP.
- **A manufacturer that needs signed payloads defines a capability for it.**  The signature sits inside the payload.  The protocol carries it opaquely and the consumer verifies it against the key published in the spec entry.  Key rotation, revocation and compromise are that capability's business too, not OGDP's.
- **What a signature would establish, if it were used.**  Integrity of the bytes since signing and that the signer held the private key.  No intent, uniqueness, authorisation or confidentiality.
- **Replay is the binding's problem.**  `sequence` wraps and an attacker can choose it so it can't stop a replay.  The binding's authentication is the defence, or there is none.
- **Confidentiality is the binding's job.**  A frame carried over an unencrypted medium is readable by anyone on it.

---

## 12. Errors

`0x8` carries the `correlation` of the failed request and a code:

| Code   | Meaning                        | Class                                       |
| ------ | ------------------------------ | ------------------------------------------- |
| `0x01` | Malformed frame                | permanent for that frame                    |
| `0x02` | Reserved                       | -                                           |
| `0x03` | Unknown capability             | permanent                                   |
| `0x04` | Bad payload                    | permanent for that payload                  |
| `0x05` | Unauthorised                   | permanent until the device's policy changes |
| `0x06` | Busy                           | retryable                                   |
| `0x07` | Rate limited                   | retryable after a delay                     |
| `0x08` | Not available                  | transient: the capability may return        |
| `0x09` | Reserved                       | -                                           |
| `0x0A` | Transfer incomplete or corrupt | retryable: resume from the reported offset  |
| `0x0B` | Not implemented                | permanent                                   |
| `0x0C` | Resource limit exceeded        | permanent until the request is smaller      |
| `0xFF` | Internal                       | transient                                   |

**When an error may be sent.**  Only for a frame that carries a correlation - `0x5`, `0xB` or `0xD`.  Those are the only types where the sender is waiting for something.  A malformed `0x4`, a stray data frame or an unparseable header is **discarded silently**, because there is no correlation to answer with and a reply would itself be guesswork.  An `0x8` is never answered with another `0x8`.

**Payload.**  An error carries a 16-bit `correlation` and a one-octet `code`.  Code `0x0A` is the single exception: it is followed by a 32-bit `first_missing_offset`, so a transfer can resume (Section 9).

**Retryability is a hint, not an instruction.**  Each code carries a class and the class answers one question: if the same request were sent again, could it succeed?  A retryable code says it might while a permanent one says it will not until something about the peer changes.  The class says nothing about how long to wait, how many times to try or whether to try at all - OGDP defines no backoff and no retry limit, leaving that decision to the requester.  The correlation rules in Section 10 keep it bounded - a request that times out is forgotten and a late answer to it is discarded.

A device answers an unknown capability with `0x03`; it does not silently ignore a request.  Data (`0x4`) for an unknown capability is ignored because there is nothing to answer.

---

## 13. Transport bindings

A binding defines four things:

1. How a frame maps onto its own units.
2. The largest frame it can carry.
3. What it already guarantees.
4. How it handles a frame that will not fit.

OGDP has no fragmentation of its own.

| Binding  | Protocol name carried by                              | Unit                                 | Largest frame | What it guarantees                                               |
| -------- | ----------------------------------------------------- | ------------------------------------ | ------------- | ---------------------------------------------------------------- |
| `wss`    | `Sec-WebSocket-Protocol: ogdp.v1`                     | one binary message per frame         | 65,558        | ordering, delivery, integrity; TLS authentication if configured  |
| TCP      | `"OGDP"` and a version byte, then frames back to back | byte stream                          | 65,558        | ordering, delivery, TCP checksum                                 |
| UDP      | `"OGDP"` + version 0x01, then the frame               | one datagram per frame               | 1,447         | nothing                                                          |
| BLE GATT | service UUID (see below)                              | byte stream over two characteristics | 4,096         | ordering per notification, link CRC; integrity only with bonding |

### **TCP**
A byte stream with no message boundaries.  The initiator sends the hello - the four ASCII octets `O`, `G`, `D`, `P` (0x4F 0x47 0x44 0x50) followed by the version octet 0x01 - immediately after the connection is established and before any frame.  A receiver MUST discard bytes until it has seen a valid hello and MUST close the connection if the version doesn't match.  Frames then follow back to back - the receiver reads 23 bytes of header, then `length` bytes of payload and repeats.  Frames may be split or coalesced arbitrarily.  Its maximum frame is the protocol maximum, 65,558.

### **UDP**
One datagram carries exactly one frame and **every datagram begins with the five-octet hello** (because a datagram binding has no association in which to remember it).  A datagram whose first five octets are not a valid hello, or whose version doesn't match, is discarded.  The hello counts toward the datagram: 1,452 octets of IP payload leaves room for IPv6 headers on a 1,500-octet MTU, so the maximum frame is 1,447.  A datagram longer than the frame it declares is malformed and discarded; a datagram shorter than the declared length is a truncated frame and discarded silently (Section 4).  Loss, duplication and reordering are expected, so a sender that cares sets `ACK_REQ`.  There is no protocol-level fragmentation and IP fragments are not a substitute.

### **WebSocket.**
One binary message carries exactly one frame.  WebSocket handles its own fragmentation; OGDP never splits a frame across messages and a receiver does not parse across them.  The maximum is the protocol maximum, 65,558, unless the implementation declares a lower one.  A message whose declared length exceeds the implementation's maximum is rejected without buffering it.

### **BLE GATT.**
The service UUID is `e03396d6-213d-4dd8-a44a-ee7c8a4fcf33`; a device that advertises puts it in the advertisement and it is always present in the GATT table.  Two characteristics carry the frame byte stream:

| Characteristic   | UUID                                   | Properties                              |
| ---------------- | -------------------------------------- | --------------------------------------- |
| Device to engine | `b6f8c9d6-f185-4c4c-a1c5-e866c89bcf42` | Notify; Indicate at the device's option |
| Engine to device | `7706f3cc-b8dc-4cb1-9b57-3597e24b7cf2` | Write, Write Without Response           |

A frame may span any number of notifications or writes on its characteristic and the receiver reassembles by the header's `length`.  Frames are not interleaved - one frame is completed on a characteristic before the next begins on it.  At the 23-byte default MTU the ATT payload is 20 bytes, which can't hold the 23-byte header, let alone a payload; an MTU of 185 (182 usable) leaves room for a useful frame.  Notifications give throughput, indications give per-frame confirmation.  The binding's maximum frame is 4,096 octets, chosen such that a receiver's reassembly buffer is bounded regardless of what a peer declares.  These three UUIDs are fixed by this specification and are never reassigned.

### **Resource limits**
Every receiver MUST know its binding's maximum frame size before it reads a length and MUST reject, without allocating, any frame whose header plus payload would exceed it.  A length field is untrusted input - allocating on it before the bytes arrive can exhaust a peer's memory.  A partial frame that stops advancing for the binding's reassembly timeout - 10 seconds is RECOMMENDED - is discarded and its buffer freed.  An oversized frame is refused with `0x0C` when the frame is a `0x5`, `0xB` or `0xD` whose correlation survived and discarded otherwise.

### **What a binding should state**
* The largest frame it can carry
* Whether order is preserved
* Whether delivery is reliable
* Whether it fragments
* How it reassembles
* What integrity, authentication and confidentiality it provides.

The protocol requires none of those guarantees - which ones a deployment needs and what it does when one is absent is the implementer's decision.  A binding that can't give one carries a risk the deployment accepts.

### **SOURCE_OMITTED**
`SOURCE_OMITTED` zeroes the source field for bindings where the peer is already known (a BLE link, a WebSocket).  The layout doesn't change; the field is still six bytes and still at offset 9.  A shared medium always carries the source and where more than one peer can hear the medium, an omitted source can't be resolved to a sender at all so the flag requires a one-to-one association that identifies the peer (Section 11).

---

## 14. The spec list

The Registry is a git repository - one YAML file per organisation and one per type.  Those YAML files are the source of truth; the registry build converts the entries to JSON and serves that JSON from a stable URL.  It is **normative for meaning and descriptive for bytes**.

An entry carries `manufacturer` (the M-ID) and `type` (the T-ID), each a 16-bit integer, `name` (string), an optional `description` (string), an optional `doc_url` (string) and `status` (`active` / `deprecated`), followed by a capability table.  That pair is the registry key for the product: 32 bits, permanent.  `doc_url` points to specialist documentation only - data validation rules, detailed `struct` byte layouts, and the key material and verification rules of a signed capability; everything needed to understand and decode the declared capabilities belongs in the entry itself.

| Field          | Type                                                                                                                                      | Applies to       | Purpose                                                                                                                                                                                                     |
| -------------- | ----------------------------------------------------------------------------------------------------------------------------------------- | ---------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `id`           | integer, 16-bit                                                                                                                           | every capability | The capability ID, `0x0010`–`0xFFFF` (`0x0000`–`0x000F` are reserved for the protocol)                                                                                                                      |
| `name`         | string                                                                                                                                    | every capability | Human label, for authors and diagnostics                                                                                                                                                                    |
| `description`  | string, optional                                                                                                                          | every capability | Human explanation for controllers and tooltips - what it reports, accepts or when it triggers                                                                                                               |
| `direction`    | enum: `send`, `receive`, `both`                                                                                                           | every capability | Who may initiate it; descriptive only and never enforced                                                                                                                                                    |
| `unicast_only` | boolean, optional                                                                                                                         | any capability   | true where a group-addressed request naming it must be ignored                                                                                                                                              |
| `format`       | enum: `int8`, `uint8`, `int16`, `uint16`, `int32`, `uint32`, `int64`, `uint64`, `float16`, `float32`, `float64`, `bool`, `text`, `struct` | every capability | The programming data type to decode into (ISO/IEC 9899 exact-width integers, IEEE 754-2019 binary16/32/64, one-octet bool, UTF-8 text, or consumer-defined struct bytes); multi-octet values are big-endian |
| `unit`         | string, optional                                                                                                                          | numeric formats  | A UCUM code (ucum.org/ucum, case-sensitive) under the ISO 80000-1 quantity/unit model - `m/s`, `J`, `Cel`, `%`, `1` for dimensionless                                                                       |
| `scale`        | integer, optional                                                                                                                         | integer formats  | Power of ten to apply to the integer value, so 2 means the value is in hundredths; fixed-point decimal                                                                                                      |
| `range`        | array of two numbers, optional                                                                                                            | numeric formats  | Valid bounds, for validation and display                                                                                                                                                                    |
| `enum`         | map: value to label, optional                                                                                                             | integer formats  | A label for each discrete value (an enumeration is an integer format with an `enum` map)                                                                                                                    |
| `max_hz`       | integer, optional                                                                                                                         | streams          | Highest rate the device will deliver                                                                                                                                                                        |
| `timestamp`    | string, optional                                                                                                                          | `TIMESTAMP` set  | The epoch and unit of the 48-bit value, and optionally its resolution                                                                                                                                       |

Units and formats follow published standards.  A unit is a **UCUM code** (ucum.org/ucum) in the case-sensitive form, under the quantity and unit model of ISO 80000-1:2022: a quantity is a number times a unit, `%` means 0.01 and dimensionless values use the UCUM unity `1`.  A format names a programming data type: fixed-width integers per ISO/IEC 9899 (`intN_t` / `uintN_t`, two's complement), floats per IEEE 754-2019 (`binary16` / `binary32` / `binary64`), one-octet `bool`, UTF-8 text per RFC 3629 / ISO/IEC 10646, or consumer-defined `struct` bytes.  Data-validation rules of a finer grain than these fields - regular expressions, length limits, checksums, cross-field constraints - are specialist documentation for `doc_url`.

Nothing limits what a capability may carry.  An entry describes how a consumer may interpret a payload; a payload the entry does not describe is still valid and is carried and reported as opaque bytes.  A capability may carry a number, a string, a serialised record or an image; only its size is bounded by the protocol.

Each product's entry defines its own capability IDs.  If a manufacturer wants the same command to work across its whole fleet, it defines the same ID with the same payload in each of its products' entries; the protocol does not enforce that and a device that doesn't implement an ID simply ignores a group-addressed frame naming it.

A capability whose payload carries a signature defines its own key material and verification rules in its documentation (`doc_url`).  The protocol does not standardise either and doesn't look inside the payload (Section 1).

A device MUST NOT set the `TIMESTAMP` flag unless its type's entry declares the epoch and unit of the value; a resolution MAY also be declared.  The declaration is for the consumer; OGDP itself never interprets a timestamp and guarantees nothing about a device's clock (Section 4, Timestamp).

Allocation: M-IDs are issued by pull request - `0x0000` is the wildcard and is never allocated, `0xFF00–0xFFFE` are reserved for unregistered devices and `0xFFFF` is reserved, leaving 65,279 assignable.  T-IDs are the manufacturer's own (`0x0001`–`0xFFFF`) and never shared between different products.  Capability IDs are the manufacturer's own, except `0x0000–0x000F`, which OGDP reserves.  **Nothing is ever reallocated.**  A withdrawn type is marked `deprecated` and stays addressable forever - a withdrawn product still exists and a saved rule or log row naming it must never silently point at something else.

A device whose type has no entry still works: it announces its capabilities, an engine can address it and nothing can be *interpreted* until someone imports its spec list.  That is the intended failure mode - the protocol doesn't require the registry to function.

A device operating under a controller-assigned M-ID and T-ID is interpreted through the controller's mapping.  The registry entry for the assigned pair may not describe the device and the protocol offers no way to recover the configured pair - that record and its management belong to the controller.

### Compliance
A registry entry is what grants the **OGDP Compliant** claim (Section 3): the registry's admission rules decide what a product must show to be admitted and nothing in the protocol checks it.  A consumer that needs the claim looks the pair up.

---

## 15. Conformance

Conformance is per role and each clause is something that can be tested.

A **device** conforms when it:

- Emits and parses the 23-byte header with big-endian fields and the bit order of Section 4
- Accepts frames matching its own address by the predicate in Section 3 and ignores every frame that does not.
- Sends `0x1` before any other frame after a boot and `0x2` within two seconds of it or on request to capability `0x0000`.
- Answers every `0x5` addressed to it individually with `0x6` or `0x8`; a group-addressed `0x5` isn't answered, except capability `0x0000` (Section 5).
- Discards a duplicate without executing it.
- Implements capability `0x0000`, the address assignment capabilities `0x0001` and `0x0002`.  A device may expose no capability of its own.

An **engine** conforms when it:

- Builds addresses per Section 3 and parses the header per Section 4.
- Handles `0x1` and `0x2` idempotently, including a repeat after a reconnect.
- Implements `0x4`, `0x5`/`0x6` and `0x8`.
- Retains a capability list across a disconnect.
- Discards an unparseable frame silently.

A **binding** conforms when it carries frames the way Section 13 describes for it and uses the protocol name.  What the transport guarantees - order, delivery, integrity, authentication, confidentiality - is not part of conformance - OGDP neither asks for such guarantees nor rules them out.  Choosing one that lacks a guarantee is the implementer's decision to make.

An optional **relay** conforms when it forwards frames without altering any header field, preserves order per source and never answers on a device's behalf.  A relay that rewrites addresses is a proxy and is out of scope.

Optional features are per message type and the answer for an absent one is defined:

| Type              | If the receiver doesn't implement it                |
| ----------------- | --------------------------------------------------- |
| `0x9` keep-alive  | ignore                                              |
| `0xB` stream open | answer `0x0B` Not implemented                       |
| `0xD` transfer    | answer `0x0B` with the `transfer_id` as correlation |
| all others        | mandatory                                           |

A sender that opens a stream or starts a transfer therefore receives a positive indication when the feature is absent, rather than silence.  Those three are the only optional features in the protocol.  Every other message type must be implemented by every conforming receiver.  There is no defined way for a receiver to decline one.

### **Conformance is not Compliance**
Everything above is a technical property that can be tested without checking with anyone - a device that meets it conforms whether or not it is registered and an unregistered device in `0xFF00–0xFFFE` can conform fully.

**OGDP Compliant** is the narrower, administrative claim - a registry entry (Section 3) is the only thing that grants it.  It changes none of the clauses above.

### Test vectors

Each one is a check an implementation can run to verify correct functioning.  A difference in any of them is a genuine interoperability fault.

| #   | Case                                             | Input                                                                                                      | Expected                                                                                                                                   |
| --- | ------------------------------------------------ | ---------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| 1   | Parse an introduction                            | `11 00 00 00 00 00 00 00 00 00 01 00 01 00 01 00 05 00 00 00 00 00 00 00 00 00 01 01`                      | type `0x1`, destination broadcast, source `0001 0001 0001`, `TIMESTAMP` clear so the field is zeros, `boot_id` 1, `announcement_follows` 1 |
| 2   | Address matching against device `0001 0002 0003` | destinations `0001 0002 0003`, `0001 0002 0000`, `0001 0000 0000`, `0000 0000 0000`, then `0002 0002 0003` | accept, accept, accept, accept, reject                                                                                                     |
| 3   | Announcement deduplication                       | a `0x2` whose payload is `00 04 00 01 00 02 00 02 00 00`                                                   | capabilities `{1, 2}`: `0x0000` ignored, duplicate removed                                                                                 |
| 4   | Duplicate frame                                  | the same source and `sequence` twice inside the window                                                     | the second is discarded, nothing is executed and an acknowledgement is repeated if one was requested                                       |
| 5   | Sequence wrap                                    | `sequence` 255 then 0 from one source in one boot                                                          | both accepted, the window advances across the wrap                                                                                         |
| 6   | Transfer CRC mismatch                            | an `End` whose `crc32` disagrees with the bytes received                                                   | `0x8` with `correlation` = `transfer_id`, code `0x0A` and a `first_missing_offset`; nothing delivered                                      |
| 7   | Type-only destination                            | a frame addressed to `0000 0002 0000`                                                                      | accepted by every device whose T-ID is 2, whatever its M-ID                                                                                |
| 8   | Truncated frame                                  | a declared length of 20 with only 12 bytes delivered                                                       | discarded silently; no error is sent                                                                                                       |
| 9   | Duplicate inside the window                      | after accepting 98, 99 and 100 in order, a frame with 98 again                                             | duplicate; discarded, not executed, re-acknowledged if requested                                                                           |
| 10  | Late arrival inside the window                   | after accepting 100 and 102, a frame with 101                                                              | accepted as late; not counted as new                                                                                                       |
| 11  | Too old                                          | after accepting up to 140, a frame with sequence 100                                                       | discarded silently (more than 32 behind)                                                                                                   |
| 12  | Resynchronisation                                | sequence 100 then 140                                                                                      | both accepted; the window resets at 140; 101–139 are lost                                                                                  |
| 13  | Correlation reuse after timeout                  | correlation 7 times out, then a new request uses 7                                                         | accepted; a late response for the old request is discarded                                                                                 |
| 14  | Assign M-ID and T-ID                             | `0x5` to a fully qualified address, capability `0x0001`, payload `03 FF 01 00 03`                          | flags 3 (both present), M=`0xFF01`, T=3; empty `0x6`; later frames use the new values                                                      |
| 15  | Assign a registered M-ID                         | capability `0x0001`, payload `01 00 02` (M-ID `0x0002`)                                                    | `0x8` code `0x04`, because the result would be outside the unregistered range; the address is unchanged                                    |
| 16  | Release assignment                               | capability `0x0002`, empty payload                                                                         | empty `0x6`; the device returns to its configured M-ID and T-ID                                                                            |

---

## 16. Reserved values

| Item         | Value                            | Meaning                                       |
| ------------ | -------------------------------- | --------------------------------------------- |
| Address      | `0000 0000 0000`                 | Broadcast                                     |
| M-ID         | `0x0000`                         | Wildcard; never a device value                |
| M-ID         | `0xFF00–0xFFFE`                  | Reserved for unregistered devices             |
| M-ID         | `0xFFFF`                         | Reserved                                      |
| T-ID         | `0x0000`                         | Any T-ID (requires D-ID `0x0000`)             |
| D-ID         | `0x0000`                         | Any D-ID                                      |
| Capability   | `0x0000`                         | Re-announce                                   |
| Capability   | `0x0001`                         | Assign address                                |
| Capability   | `0x0002`                         | Release address                               |
| Capability   | `0x0003–0x000F`                  | Reserved for the protocol                     |
| Capability   | `0x0010–0xFFFF`                  | Defined by the spec list                      |
| Message type | `0x0`                            | Invalid                                       |
| Message type | `0xF`                            | Extended type                                 |
| Source       | all zeros, with `SOURCE_OMITTED` | Not asserted; the binding identifies the peer |
| Flags        | bits 4–7                         | Reserved                                      |




