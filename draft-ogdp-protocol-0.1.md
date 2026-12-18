Internet-Draft                                                    Odskee
Intended status: Informational                          14 December 2026
Expires: 14 June 2027

                  Open General Device Protocol (OGDP)
                         draft-ogdp-protocol-0.1

                              "Odskee"
               20175889+odskee@users.noreply.github.com

Abstract

   This document specifies the Open General Device Protocol (OGDP), a
   transport-independent message protocol for exchanging device data
   between devices and the applications that control them.  OGDP carries
   device identity, addressing, duplicate detection and opaque payloads.
   It does not define the meaning of any payload: that is published
   separately by each manufacturer in a machine-readable specification
   entry.  The protocol is intended for constrained devices, links that
   lose and reorder frames and deployments in which no central server
   is reachable.

Status of This Memo

   This document is an independent draft written in the style of an
   Internet-Draft.  It has not been submitted to the IETF and is not an
   IETF document.  It is published for review and implementation.

   This Internet-Draft will expire on 14 June 2027.

   Discussion of its content should be directed to the author.

Copyright Notice

   Copyright (c) 2026 Odskee.

   This document is published for review and implementation.  It is not
   an IETF contribution and no IETF Trust license applies to it.  The
   license of this document, the patent position and the rules for the
   OGDP Compliant mark are stated on the project's own site, not here.

Table of Contents

   1.  Introduction
   2.  Protocol Model
   3.  Identifiers
   4.  Frame Format
   5.  Message Types
   6.  Device Lifecycle
   7.  Capabilities
   8.  Streams
   9.  Historical Data and Transfers
   10.  Reliability
   11.  Transport Bindings
   12.  Error Handling
   13.  The OGDP Registry
   14.  Conformance
   15.  Implementation Guidance
   16.  Security Considerations
   17.  IANA Considerations
   18.  References
   Appendix A. Frame Grammar (ABNF)
   Appendix B. Test Vectors
   Appendix C. Worked Example
   Appendix D. Changes since draft-ogdp-protocol-04
   Acknowledgements
   Authors' Addresses
   (page numbers are inserted when the document is rendered)

1. Introduction

1.1. Scope

   OGDP is an application-layer protocol.  It defines how devices are
   identified and addressed, how a device announces its capabilities,
   and how frames carrying data, commands, state and streams are
   exchanged.  The meaning of the contents carried by those frames is
   left for separate definition.

   This separation forms the central design decision of the protocol.
   A manufacturer publishes a spec list: a machine-readable
   description of its product's capability identifiers, payload
   formats, units and human labels.  A consumer imports that
   description to interpret the data it receives.  OGDP transports
   payloads without parsing them, so a receiver holding no spec list
   can still address, transport and log the bytes.

1.2. Design Principles

   Every decision in this document follows from five principles.

   P1.  Semantics remain outside the protocol.  A sender or receiver
   moves data under a capability identifier alone, and that
   identifier is sufficient for transport.

   P2.  Simplicity governs the design.  A fixed header, integer
   addresses and thirteen message types carry the protocol, with
   protocol and capability negotiation absent and with no handshake
   for a device to implement.  Address assignment proceeds as a
   defined configuration exchange rather than negotiation.  An 8-bit
   microcontroller parses a frame through a structure overlay.

   P3.  The network is treated as untrusted and unreliable.  Frames
   may be lost, duplicated, reordered or forged.  Reliability stays
   bounded and optional, with authentication belonging to the
   transport binding.

   P4.  Devices carry no runtime registry dependency.  A device's
   configured address is its default, reachable with no server,
   registry or broker.  A peer may reassign it temporarily (Section
   3.4), yet nothing is looked up at runtime and no service needs to
   be present.

   P5.  Meaning is published through spec lists.  There's no version
   negotiation for payloads, and capability discovery extends only
   to a list of identifiers.

1.3. Synopsis

   A device holds a 48-bit address built from a 16-bit M-ID, a 16-bit
   T-ID and a 16-bit D-ID.  It broadcasts an Introduction frame and a
   Capability Announcement when it starts.  An engine hearing the
   announcement learns which capability identifiers the device
   supports, while what they mean comes only from the manufacturer's
   spec list.

   To read a value, an engine sends a Request naming a capability and
   a correlation identifier, and the device answers with a Response.
   To receive a continuous value, either side opens a Stream, after
   which data arrives as Data frames until the stream closes.  A
   device returning after time offline may deliver its backlog as a
   Transfer, which is atomic: records become visible only once the
   whole set has arrived and its checksum matches.

   A command may be addressed to one device, to every device of a
   product type, or to every device from a manufacturer.  The latter
   two forms let one frame configure a fleet.  Acknowledgements
   confirm that a frame arrived and parsed.

   Operation needs no connection, session or runtime registration: a
   device is reached at its configured address, which a peer may
   reassign temporarily for one boot.  The registry publishes what
   addresses mean for consumers to consult, and a device never
   consults it at runtime.  A frame delimits itself, while the
   binding decides how frames map onto its own units, and security
   belongs to that binding.

1.4. Requirements Language

   The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT",
   "SHOULD", "SHOULD NOT", "RECOMMENDED", "NOT RECOMMENDED", "MAY", and
   "OPTIONAL" in this document are to be interpreted as described in BCP
   14 [RFC2119] [RFC8174] when, and only when, they appear in all
   capitals, as shown here.

1.5. Terminology

   Device:    A participant that announces capabilities and exchanges
              frames.  A device has an address.

   Engine:    A participant that addresses devices: a controller,
              referee system, game engine, farm system or similar.  An
              engine is itself a device with its own address.

   Capability: One numbered way of interacting with a device: a value
              it reports, a command it accepts, or a stream it emits.

   Spec list: The manufacturer's published description of what its
              capabilities mean.  Not part of the wire format.

   Address:   A 48-bit value of M-ID, T-ID and D-ID (Section 3).

   M-ID:      The 16-bit maker field of an address: the number
              allocated to a maker, or one it chooses in the
              unregistered range (Section 3).

   T-ID:      The 16-bit product field of an address: the maker's own
              number for a product (Section 3).

   D-ID:      The 16-bit unit field of an address: the maker's own
              serial within a product (Section 3).

   Fully qualified address:
              An address whose M-ID, T-ID and D-ID are all non-zero: it
              names one individual device.

   Partially qualified address:
              An address with at least one zero field, used to reach a
              set of devices.  The all-zero address is the broadcast
              form.

   Frame:     One OGDP message: a 23-octet header and a payload.

   Binding:   A mapping of OGDP frames onto a transport's units, with a
              statement of what that transport guarantees.

2. Protocol Model

2.1. Roles

   OGDP defines two roles with no hierarchy between them.  A device
   serves capabilities while an engine consumes or commands them, a
   behavioural distinction rather than a structural one: a frame is
   addressed to a device, and the sender may belong to either role.
   A device MAY command another device.

   An engine need not be present, need not register, and need not
   acknowledge anything for the protocol to proceed.  A device
   announces into whatever medium it is attached to, and it operates
   whether or not anyone is listening.

2.2. Addressing Model

   Every participant holds a 48-bit address arranged hierarchically
   as M-ID, then T-ID, then D-ID.  A zero in a trailing field means
   "any", which supports group addressing with no flags, lookup
   tables or aliases.

   Addressing works with no service at runtime.  There is no join,
   lease, registration with a server or conflict resolution.  A
   device's configured address is its default, although a peer may
   reassign the M-ID and T-ID temporarily for one boot (Section 3.4)
   while the D-ID is never reassigned.  Two devices can still share
   an address when a manufacturer reuses a type and serial, or when
   a peer assigns the same temporary address to two devices, and the
   protocol cannot detect either case.

2.3. Capabilities and Meaning

   A capability is a 16-bit identifier, and on the wire that
   identifier is the whole of it.  What the capability does is
   defined in two places only:

   *  The manufacturer's spec list, which a consumer imports; and

   *  The message type used, which says whether the frame is data, a
      request, a response, a stream operation or a transfer.

   Payload bytes are opaque to OGDP.  The protocol MUST NOT inspect a
   payload to route, validate or authorize a frame.

3. Identifiers

3.1. Address Format

   An address holds 48 bits, transmitted most significant octet first:

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5
     +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
     |              M-ID             |
     +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
     |              T-ID             |
     +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
     |              D-ID             |
     +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                    Figure 1: 48-bit Address Layout

   M-ID
       16 bits, allocated by the OGDP registry.  0x0000 is the wildcard
       and is never a device's value; 0xFF00 to 0xFFFE are permanently
       reserved for unregistered devices; 0xFFFF is reserved.

   T-ID
       16 bits, assigned by the manufacturer to a product.  0x0000 is
       the wildcard.

   D-ID
       16 bits, assigned by the manufacturer to a unit within a product.
       0x0000 is the wildcard.

   A device never uses 0x0000 in any field: its M-ID, T-ID and D-ID
   are all non-zero.  0x0000 means "any" in a destination and never
   identifies anything.

   The registry key for a product is the pair (M-ID, T-ID), 32 bits, and
   is permanent.

   Allocation is administrative rather than operational.  The
   registry assigns an M-ID so that addresses stay unique, yet
   nothing in the protocol consults the registry at runtime.  A
   device knows its own address from firmware, and an engine uses
   numbers it has been given.  Two participants communicate with no
   registry access, no lookup and no network beyond the binding
   between them.

   Unregistered devices.  A device with no registry allocation MUST
   use an M-ID in 0xFF00 to 0xFFFE.  Those 255 values are reserved
   permanently: they are never allocated to a manufacturer, so an
   unregistered address can never later collide with a registered
   one, and a device that starts in this range stays there.  An
   unregistered device also:

   *  chooses its T-ID from 0x0001 to 0xFFFF however its manufacturer
      prefers -- a product number, a project name, a counter, a hash.
      Nothing allocates the value and nothing in the protocol inspects
      it;

   *  chooses its D-ID the same way, from 0x0001 to 0xFFFF: a serial
      number, a production counter, a random value.  Uniqueness within a
      product is the manufacturer's own business, and nothing enforces
      it;

   *  accepts that its address is a claim rather than an allocation:
      two unregistered devices may share a fully qualified address, the
      protocol cannot detect it, and a collision is resolved by the
      operator changing one address; and

   *  may not be described as OGDP Compliant in product markings,
      packaging, advertising, documentation or a spec list (Section
      13.5).

   An unregistered address is neither a lesser device nor a staging
   state.  It addresses a product that has not been entered in the
   registry -- an enthusiast design, a short run, a prototype taken
   to a game -- and it behaves exactly as a registered one does on
   the wire: it announces, is addressed, streams and transfers under
   the same rules.  The costs are the two above: the address is a
   claim rather than an allocation, and the product may not carry
   the compliance mark.

   A device with a registered manufacturer MAY use any type from 0x0001
   to 0xFFFF, because the manufacturer prefix makes it unique across
   makers.

3.2. Address Matching

   A zero field in a destination acts as a wildcard, so one address
   reaches one device, a product, a manufacturer, a product across
   manufacturers, or everything.  An address with no zero field is a
   fully qualified address and names one device, while any address
   with a zero field is a partially qualified address and names a
   set.  A frame addressed to A is accepted by a device whose own
   address is D when every field of the destination is zero or equal
   to the device's:

      (A.M == 0 or A.M == D.M) and (A.T == 0 or A.T == D.T) and (A.D ==
      0 or A.D == D.D)

   Because a device never has a zero field, the all-zero destination
   reaches every device and no device can be confused with a wildcard.

   Two destination shapes are invalid, since they would match by
   coincidence rather than intent: a type wildcard requires a device
   wildcard (T = 0 implies D = 0), and a manufacturer wildcard
   requires a device wildcard (M = 0 implies D = 0).  The type-only
   form 0000 TTTT 0000 is deliberate: it reaches a product even after
   its manufacturer number changes, which is what a maker buy-out
   looks like.  Targeting by type alone reaches wider than M-ID and
   T-ID together, and choosing between them is the sender's call.  A
   receiver that sees a destination of an invalid shape discards the
   frame.

   Table 1 shows the forms.

      +-------------------------+-----------------------------------+
      | Address                 | Reaches                           |
      +-------------------------+-----------------------------------+
      | 0000 0000 0000          | Every device (broadcast)          |
      | MMMM 0000 0000          | Every device from manufacturer M  |
      | 0000 TTTT 0000          | Every device of type TTTT, any M  |
      | MMMM TTTT 0000          | Every device of type M/T          |
      | MMMM TTTT DDDD (D != 0) | Exactly one device                |
      +-------------------------+-----------------------------------+

              Table 1: Address Forms

3.3. Reserved Values

   Table 2 collects every reserved value in the protocol.

      +----------------+--------------------+------------------------+
      | Item           | Value              | Meaning                |
      +----------------+--------------------+------------------------+
      | Address        | 0000 0000 0000     | Broadcast              |
      | M-ID           | 0x0000             | Wildcard; not a device |
      | M-ID           | 0xFF00 - 0xFFFE    | Unregistered devices   |
      | M-ID           | 0xFFFF             | Reserved               |
      | T-ID           | 0x0000             | Any T-ID (D-ID is 0)   |
      | D-ID           | 0x0000             | Any D-ID               |
      | Capability     | 0x0000             | Re-announce            |
      | Capability     | 0x0001             | Assign address         |
      | Capability     | 0x0002             | Release address        |
      | Capability     | 0x0003 - 0x000F    | Reserved for protocol  |
      | Message type   | 0x0                | Invalid                |
      | Message type   | 0xE                | Reserved               |
      | Message type   | 0xF                | Extended type          |
      | Extended type  | 0x00               | Invalid                |
      | Error code     | 0x02               | Reserved               |
      | Error code     | 0x09               | Reserved               |
      | Source         | all zeros (flag)   | Not asserted           |
      | Flag bits      | 4 - 7              | Reserved               |
      +----------------+--------------------+------------------------+

              Table 2: Reserved Values

3.4. Controller-Assigned Addresses

   A device is not limited to the M-ID and T-ID in its firmware: a
   controller may assign temporary values for the duration of one
   boot, while the D-ID never changes.

   *  The device uses its configured M-ID and T-ID until a controller
      assigns others.

   *  A peer assigns by sending a fully qualified request to
      capability 0x0001 (Section 5.17), naming an M-ID, a T-ID, or both.
      A controller is simply the party that usually performs the
      assignment in a deployment; the protocol gives it no special
      authority.

   *  Every value assigned MUST come from the unregistered range: M-ID
      0xFF00 to 0xFFFE, T-ID 0x0001 to 0xFFFF. A request that would
      leave the device outside that range is refused with error 0x04 and
      nothing changes, including a request that omits the M-ID while the
      device's current M-ID is registered, since the result would be a
      registered address.

   *  Any device supports this, whether its configured M-ID is
      registered or already in the unregistered range.  Inside that
      range an assigned device is indistinguishable from one that was
      never registered; the controller's mapping is the only record of
      which is which.

   *  The assignment takes effect for every frame after the response.
      The device uses the assigned M-ID and T-ID in its source address,
      and other participants MUST use the assigned values when
      addressing it in the destination field.

   *  An assigned address is volatile.  It remains effective until the
      device next enters the Boot state (Section 6), until capability
      0x0002 releases it, or until another assignment replaces it.
      Entering Boot restores the configured M-ID and T-ID.

   *  Assignment changes addressing only.  It does not alter the
      device's underlying manufacturer, product or capabilities, and it
      does not reset its boot_id or its sequence.

   *  A partially qualified request naming 0x0001 or 0x0002 is
      ignored, like every other group-addressed request: one assignment
      must name one device.

   *  After the new values take effect the device SHOULD send an
      Introduction and then an Announcement from the new address,
      keeping the same boot_id, so that peers can learn its
      capabilities.  A peer treats the new address as a new peer
      identity: its duplicate window and correlation table start empty,
      while the device's sequence continues.

   *  OGDP neither authenticates nor authorizes assignment.  A
      deployment that needs that uses a binding or a manufacturer
      mechanism (Section 16).

   *  Two devices may be assigned the same address; the protocol
      cannot detect it, and avoiding it is the controller's
      responsibility.

4. Frame Format

4.1. Header Layout

   Every frame begins with a 23-octet header.  The header carries no
   optional fields, so every field keeps a constant offset and a
   structure overlay is exact.

      +--------+--------+--------------------------------------------+
      | Offset | Length | Field                                      |
      +--------+--------+--------------------------------------------+
      | 0      | 1      | Version (4 bits) | Message type (4 bits)   |
      | 1      | 1      | Flags                                      |
      | 2      | 1      | Sequence                                   |
      | 3      | 6      | Destination address                        |
      | 9      | 6      | Source address                             |
      | 15     | 2      | Payload length                             |
      | 17     | 6      | Timestamp (meaningful only with flag)      |
      | 23     | n      | Payload                                    |
      +--------+--------+--------------------------------------------+

              Table 3: Frame Layout

   The header is 23 octets and the payload begins at offset 23.  The
   timestamp occupies six octets at a fixed offset whether or not
   the sender holds a time, so the layout never varies and a parser
   never branches on where the payload starts.  The TIMESTAMP flag
   records whether those six octets carry a time, which keeps zero
   usable as time zero; when the flag is clear the field MUST be all
   zeros.  The first octet is drawn in Figure 2, with bits numbered
   from the least significant bit, so bit 7 is the leftmost column.

      7 6 5 4 3 2 1 0
     +-+-+-+-+ +-+-+-+-+
     |Version| | Type  |
     +-+-+-+-+ +-+-+-+-+

              Figure 2: First Octet

      7 6 5 4 3 2 1 0
     +-+-+-+-+-+-+-+-+
     |r|r|r|r|T|H|S|A|
     +-+-+-+-+-+-+-+-+

              Figure 3: Flags Octet

   A: ACK_REQ, S: SOURCE_OMITTED, H: HISTORICAL, T: TIMESTAMP, r:
   reserved.  The mask for each flag is given in Table 4.

4.2. Version and Message Type

   The version occupies bits 7 to 4 of the first octet and is 1 for
   this document.  A frame claiming another version is not a version
   1 frame, and what a receiver does with it is the receiver's own
   decision: discard it, log it, or try to parse it anyway at its own
   risk.  OGDP sets no behavior here, and no error can be answered in
   any case, because an unknown layout does not locate a
   correlation.

   The message type occupies bits 3 to 0:

      0x0 Invalid; discard
      0x1-0xD Defined in Section 5
      0xE Reserved
      0xF Extended; the first payload octet is the type

   Extended type values are allocated by this specification when the
   direct types are exhausted, and they are never allocated by
   vendors.  A receiver that does not recognize an extended type
   discards the frame, and the extended type value 0x00 is invalid.

   Allocation by the specification is deliberate: a manufacturer
   needing a new operation defines a capability rather than a message
   type.  Message types serve as the protocol's verbs, while
   capabilities serve as the device's nouns.

   Versioning.  The version field exists so that an incompatible
   change is recognized rather than misparsed.  Compatible additions
   -- a new capability, a new use of a capability range, a new
   extended message type -- never change it.  There is no version
   negotiation: a sender emits one version and a receiver decides for
   itself what to do with a version it does not understand.  A future
   incompatible version takes a different protocol name on the
   binding, not a higher number in this field carrying different
   semantics.

4.3. Flags

      +-----+------+------------------+-----------------------------+
      | Bit | Mask | Name             | Meaning                     |
      +-----+------+------------------+-----------------------------+
      | 0   | 0x01 | ACK_REQ          | Wants a 0x7 acknowledgement |
      | 1   | 0x02 | SOURCE_OMITTED   | Source field is zeros       |
      | 2   | 0x04 | HISTORICAL       | Recorded, not live data     |
      | 3   | 0x08 | TIMESTAMP        | The six bytes are a time    |
      | 4-7 |      | Reserved         | Zero on send; ignored       |
      +-----+------+------------------+-----------------------------+

              Table 4: Flags

   A sender MUST NOT set a reserved bit.  A receiver MUST ignore one.

4.4. Addresses

   The destination and source fields each hold a 48-bit address as
   defined in Section 3.1.

   The source field is present in every frame.  When SOURCE_OMITTED is
   set, the sender MUST transmit six zero octets in it, and the receiver
   MUST NOT interpret the field as an address: the peer is whatever the
   binding says it is.  When the flag is clear, the source MUST NOT be
   all zeros.

   SOURCE_OMITTED MUST NOT be used on a transport that cannot identify
   the peer (Section 16): with the field zeros there is no identity in
   the frame at all, so nothing it carries can be attributed to anyone.
   This is the one property of a transport the protocol requires.

   A relay, proxy, gateway or any component that carries more than
   one device over a single association MUST NOT set SOURCE_OMITTED:
   the source field is the only identity that survives multiplexing,
   and omitting it makes two devices indistinguishable to the
   receiver.  Omitting the source is safe only where the binding
   provides a one-to-one association.

   An Introduction MUST carry a source address.  SOURCE_OMITTED MUST NOT
   be used with 0x1: the source is what tells a receiver which device,
   and therefore which spec list, the announcement belongs to.

4.5. Length

   The length is a 16-bit unsigned integer in network byte order.  It
   counts payload octets only, excluding the 23-octet header.  A
   receiver reads 23 octets of header, then length octets of payload,
   and the frame is complete.

   The length field allows a payload of up to 65,535 octets.  The
   largest legal frame is therefore 65,558 octets: 23 of header and
   65,535 of payload.

4.6. Timestamp

   The timestamp is the last six octets of the header, a 48-bit
   unsigned integer.  The TIMESTAMP flag decides what the field
   means.  When the flag is set, the six octets are a timestamp and
   may legitimately be zero.  When the flag is clear, the field MUST
   be all zeros on send and is ignored on receive.

   OGDP assigns the value no epoch, no unit and no meaning.  The spec
   list for the device's type MUST define the epoch and unit and MAY
   define a resolution; a device MUST NOT set the flag unless its type's
   entry does.  OGDP makes no guarantee
   about clock accuracy, synchronization, monotonicity, or comparability
   between devices.  A receiver MUST treat the value as the device's own
   statement, never as an ordering authority.  A device without a clock
   clears the flag and sends zeros, and the receiving engine records
   arrival time instead.

4.7. Byte and Bit Order

   All multi-octet integers are big-endian: the most significant
   octet is transmitted first.  This applies to addresses, lengths,
   timestamps, identifiers, and the CRC32 of a transfer.

   Bits are numbered from the least significant bit of each octet,
   so flag bit 0 corresponds to mask 0x01.  Bit diagrams in this
   document follow the RFC 7322 convention instead: positions are
   numbered left to right from the most significant bit, so the
   leftmost cell of an octet is its bit 7.  Where the two conventions
   meet, an explicit mask is used, as in the flag table.

4.8. Maximum Size and Truncation

   A frame that ends before the number of octets declared by its
   length is truncated.  A receiver MUST discard it silently: a
   partial frame is exactly the case in which the source and
   correlation may be the corrupted fields, so there is nothing
   trustworthy to answer.

   A frame that is complete but internally inconsistent -- a length
   shorter than the fields its message type requires, a transfer
   phase outside its range -- is malformed.  A receiver answers error
   0x01 when the frame is a Request, Stream Open or Transfer whose
   correlation survived, and discards it otherwise.

   A receiver MUST NOT allocate a buffer from an untrusted length.  It
   knows its binding's maximum frame size (Section 11) and rejects,
   without allocating, any frame whose header plus payload would exceed
   it.

5. Message Types

   The definitions below describe each type through its payload layout,
   the mandatory fields within that layout and the answer the type
   calls for, if any.  Multi-octet payload fields use big-endian order.

5.1. Introduction (0x1)

   A device sends this frame after a boot before any other frame,
   normally to the broadcast address.

      +----------------------+--------+-------------------------------+
      | Field                | Length | Meaning                       |
      +----------------------+--------+-------------------------------+
      | boot_id              | 4      | New on every boot             |
      | announcement_follows | 1      | 1: announcement within 2 s    |
      +----------------------+--------+-------------------------------+

              Table 5: Introduction Payload (5 octets)

   boot_id
      32 bits, different on every boot and ideally random.  It
      distinguishes a reboot from a duplicate frame, and a reboot resets
      the sequence number space.

   announcement_follows
      1 means a Capability Announcement will follow within two seconds.
      0 means it will not.  Any other value MUST be treated as 1.  A
      receiver that has not seen one within that window MAY request it
      through capability 0x0000.

   The Introduction carries no time of its own.  A header timestamp
   carries meaning only with the TIMESTAMP flag set and a definition in
   the device spec list (Section 4.6), and OGDP never interprets it.

5.2. Capability Announcement (0x2)

   Devices send this type with a payload holding a 16-bit count
   followed by that many 16-bit capability identifiers.

   A receiver MUST deduplicate identifiers.  An identifier of 0x0000 in
   the list MUST be ignored, because that identifier is implicit.  A
   receiver MUST retain identifiers it does not recognize, since
   interpretation depends on the spec list rather than local
   recognition.

   The payload length MUST equal 2 + 2 x count.  Any other length marks
   the frame malformed with silent discard, because an Announcement
   carries no correlation to answer with (Section 12.2).  A count of
   zero is valid and means the device currently exposes no capabilities.

5.3. Capability Update (0x3)

   This type carries the same layout as 0x2, and its list replaces the
   previous list entirely.  A capability missing from the new list
   leaves the device: both sides close any open stream on it, an
   outstanding Request naming it receives error 0x08 Not available
   unless the requester abandons it, a Response or Data frame naming it
   faces discard, and an engine drops values held for it.  The device
   itself stays up with its remaining capabilities continuing.

5.4. Data (0x4)

   Either role sends this type, whose payload opens with a 16-bit
   capability identifier followed by opaque octets.

   Whether such a frame counts as stream data or as an event depends on
   the receiver stream table: a frame for a capability with an open
   stream there is stream data, and any other is an event.  The frame
   itself carries no stream identifier for that reason.

   Data never draws an answer.  A Data frame naming an unknown
   capability is ignored.

5.5. Request (0x5)

   Either role sends this type with a payload holding a 16-bit
   capability identifier, a 16-bit correlation identifier and opaque
   octets following them.

   A Request MUST receive a Response or an Error in answer, unless
   group-addressed (Section 5.15).  A Request naming capability 0x0000
   receives an Announcement in answer instead (Section 7.3).

5.6. Response (0x6)

   Either role sends this type, whose payload holds the 16-bit
   correlation identifier copied from the Request followed by opaque
   octets.

   A receiver holding no outstanding request for an arriving Response
   MUST discard that Response silently.

5.7. Acknowledgement (0x7)

   Either role sends this type carrying the one-octet sequence number
   under acknowledgement as its payload.

   Such a frame confirms arrival of a frame with a parsable header.
   Payload content and acceptance of any request stay outside its
   scope, since Response and Error carry those outcomes.

5.8. Error (0x8)

   Either role sends this type with the correlation identifier of the
   failed request and a one-octet code as its payload (Section 12).

   A receiver MUST NOT answer an Error with another Error.

5.9. Keep-Alive (0x9)

   Either role sends this type with an empty payload to show the sender
   remains present.

   A shared medium offers no connection state for observation, so this
   type fills that gap: over radio or a datagram binding, silence alone
   signals departure with no link layer reporting it.  Over a
   connection-oriented binding the type serves no purpose and a
   receiver MAY ignore it.  Timing of the interval belongs to the
   binding rather than the protocol.

5.10. Unavailable (0xA)

   A device sends this frame to the broadcast address to mark a
   deliberate departure, carrying a one-octet reason whose values the
   implementation defines.

5.11. Stream Open (0xB)

   Either role sends this type with a 16-bit capability identifier, a
   16-bit correlation identifier and a 16-bit requested rate in hertz
   as its payload.

   The receiver answers through a Response carrying the rate it will
   actually deliver, or through an Error.  A rate of 0 asks for "as
   fast as the capability declares".

5.12. Stream Close (0xC)

   Either role sends this type with a 16-bit capability identifier and
   a one-octet reason.  A close naming a capability without an open
   stream is ignored.

5.13. Transfer (0xD)

   Either role sends this type with a payload opening in a 16-bit
   transfer identifier and a one-octet phase, followed by the body
   belonging to that phase (Section 9).

5.14. Extended Types (0xF)

   The opening payload octet carries the message type.  This
   specification controls allocation; see Section 4.2.

5.15. Reply Expectations

      +------------+--------------------------------------------------+
      | Type       | Answer                                           |
      +------------+--------------------------------------------------+
      | 0x5        | Response or Error, unless group-addressed        |
      | 0xB        | Response (accepted rate) or Error                |
      | 0xD        | Response when End completes; Error otherwise     |
      | all others | None                                             |
      +------------+--------------------------------------------------+

              Table 6: Reply Expectations

   Group-addressed requests draw no answers.  A Request to the
   broadcast address, a manufacturer or a type receives an answer from
   no device, since a reply from every device would flood the medium.
   Capability 0x0000 forms the single exception: its announcement goes
   unicast to the requester, or over the binding identifying the
   requester when SOURCE_OMITTED is set.  Answers to a group request
   never go to the group.  Stream Open, Stream Close and Transfer never
   use group addressing: each calls for a fully qualified address, and
   a group-addressed frame of those types is ignored (Sections 8 and 9).

   A device that cannot apply a group command to itself -- wrong
   state, capability unavailable, or a capability it does not
   implement -- silently skips it and MAY log locally.  It sends no
   answer, since one error per device is only noise; an engine
   needing per-device confirmation addresses the devices
   individually.

   Acknowledgements on group frames stay disallowed.  ACK_REQ MUST NOT
   appear set on a group-addressed frame.  A receiver seeing it set
   MUST ignore it.

   Unicast-only capabilities form a declared subset.  A capability MAY
   appear as unicast-only in the spec list.  A device MUST then
   silently ignore a group-addressed Request naming it, for the same
   reason all group requests stay silent.  A Request with individual
   addressing receives a normal answer.

5.16. Broadcast from a Device

   Broadcast from a device is limited to the lifecycle types: the
   Introduction (0x1), the Capability Announcement (0x2), the
   Capability Update (0x3) and Unavailable (0xA).  Every other frame
   a device sends MUST name at least an M-ID and T-ID, or a D-ID, in
   its destination.  An engine MAY broadcast any type.

5.17. Protocol Capabilities

   IDs 0x0000 to 0x000F belong to this protocol and MUST NOT receive
   manufacturer definitions.  The block divides as follows:

      0x0000   Re-announce: a Request asking the device to send its
               capability announcement.

      0x0001   Assign address: sets the M-ID, the T-ID or both for the
               duration of one boot.

      0x0002   Release address: restores the configured M-ID and T-ID.

      0x0003   through 0x000F: reserved for future protocol
               capabilities.

   Three of these stay implicit on every device: 0x0000, 0x0001 and
   0x0002.  A device can omit them from an announcement, and a receiver
   MUST treat them as implemented whether or not they appear; listing
   them causes no harm.

   Assign address (0x0001)
      The request payload is one flags octet followed by a 16-bit value
      for each bit set.  Bit 0 means an M-ID follows, bit 1 a T-ID
      follows; bits 2 to 7 are reserved and MUST be zero.  The payload
      is therefore exactly 3 octets when one bit is set and 5 when both
      are; any other length, or any reserved bit set, is answered with
      error 0x04.  Each value MUST be non-zero and from the unregistered
      range of Section 3.4.  A successful assignment is answered with an
      empty Response sent to the old address; the new values apply to
      every frame after that response.

   Release address (0x0002)
      Empty request payload.  The device returns to its configured M-ID
      and T-ID and answers with an empty Response sent to its current
      address.

   Any peer may send these, while Section 3.4 describes the deployment
   role usually carrying out an assignment.  Both MUST use a fully
   qualified address; a group-addressed request is ignored like any
   other.  A device MUST implement both.

6. Device Lifecycle

   Device operation moves across five states.  Each proceeds without
   acknowledgement, registration or the presence of an engine.

   1.  Boot.  The device resets its sequence number to zero, generates a
       new boot_id, and prepares its capability list.

   2.  Introduction.  The device broadcasts a 0x1 frame.  It MUST do so
       before any other frame after boot.

   3.  Announcement.  The device broadcasts a 0x2 frame, either
       immediately or within two seconds if announcement_follows was 1
       and the list is still being assembled.

   4.  Operation.  The device exchanges Data, Request, Response, Stream
       and Transfer frames.

   5.  Departure.  The device sends 0xA on a deliberate shutdown, or
       stops transmitting.  Silence beyond the binding's timeout means
       unavailable.

   Reconnection follows the same opening pair.  A device reconnecting
   to a binding sends 0x1 and then 0x2, or 0x3 when its capabilities
   changed during the absence.  An engine keeps the capability list
   across a disconnect, treating a lost link as distinct from a
   capability change.  The engine closes streams and marks values
   stale, yet retains the device until the binding or the operator
   directs otherwise.

   Reboot shows in the identifier.  A different boot_id means the
   device rebooted.  The engine MUST reset its sequence and duplicate
   state for that source while expecting a fresh announcement.

   Repetition carries no new meaning.  An Introduction or Announcement
   may arrive more than once, after a reboot or on request.  Receivers
   MUST treat any repeat as idempotent.

   On a lossy medium a receiver may see Data or Requests from a device
   whose announcement never arrived.  A missing capability list differs
   from an empty one: the receiver MUST NOT interpret Data, and MUST
   answer a Request naming a capability it holds no list for with
   0x03.  It SHOULD request an announcement through capability 0x0000,
   and until one arrives it may log the Data as uninterpreted while
   treating the peer as addressable but opaque.

7. Capabilities

7.1. Capability Identifiers

   A capability identifier spans 16 bits.  The spec list for a device's
   (M-ID, T-ID) pair gives it meaning, so one identifier may describe
   different things on different products; 0x0000 to 0x000F stay
   reserved for this protocol (Section 5.17) and 0x0010 to 0xFFFF
   belong to manufacturers.

   Identifiers apply regardless of the address form that carries them.
   A command sent to MMMM 0000 0000 reaches every device that maker
   sells, with each device reading the capability through its own
   type's spec list; a device lacking it ignores the frame.  An
   individually addressed request naming an unknown capability is
   answered 0x03.

7.2. Announcement Processing

   Upon receiving 0x2 or 0x3, a receiver substitutes the stored list
   with the announced one, after deduplication and removal of any
   0x0000.  Identifiers missing from the new list leave the store.
   Identifiers beyond local recognition stay retained and addressable.

   When two announcements undergo processing concurrently, the later
   one prevails.

7.3. Capability Zero

   Capability 0x0000 stays reserved on every device among those every
   device must implement, alongside 0x0001 and 0x0002 (Section 5.17).

   *  A Request naming it re-announces the capability list.  The
      request payload is an optional 16-bit maximum delay in
      milliseconds: a device waits a random interval in [0, max] before
      announcing, which spreads a discovery storm across time.  An empty
      payload means no delay.

   *  It may be group-addressed, so one broadcast discovers a network.

   *  It is implicit: it need not appear in an announcement, and a
      receiver MUST treat it as present.  Section 5.17 lists the other
      two implicit capabilities, 0x0001 and 0x0002.

   *  A Data frame naming it is ignored.

7.4. Capability Semantics

   The wire carries identifier and octets alone, without name, unit,
   scale, range, enumeration label, default, direction or payload
   format.  A capability amounts to an identifier plus a sequence of
   octets.  The spec list decides whether those octets denote a
   temperature, a position or a signature (Section 13).

8. Streams

   A stream forms a continuous flow of 0x4 frames for a single
   capability, bounded by Stream Open and Stream Close.  Stream Open
   and Stream Close MUST name a fully qualified address, since a stream
   belongs to one device and a group-addressed stream request is
   ignored.

   Each capability supports a single stream.  The capability identifier
   provides the stream identity, so two concurrent streams for one
   capability cannot be expressed.

   Opening uses 0xB with the capability, a correlation and the
   requested rate.  The receiver answers through a Response carrying
   the rate it will deliver, or through an Error.  It MAY settle for a
   rate below the request, while it MUST NOT exceed the rate the
   capability declares.

   Rate expresses a wish rather than a timetable.  A sender MAY fall
   behind the promised rate.  A rate of 0 means "as fast as the
   capability declares".

   Reopening reuses 0xB for a capability already streaming to
   renegotiate the rate.  The exchange receives the same answer as a
   first open, leaving the stream continuous apart from frames already
   in flight.

   Closing belongs to either side at any time through 0xC.  A close for
   a capability without an active stream is ignored.  Simultaneous
   closes cause no harm, with the second acting as a no-op.

   Failure has a defined signal.  A device unable to continue a stream
   sends 0xC with reason 0x02.  An engine seeing nothing across three
   expected intervals treats the stream as closed.  Either side may
   then reopen.

   Data before the answer counts differently.  A 0x4 for a capability
   forms stream data only while the receiver keeps that stream open.
   Before the Response and after a Close it counts as an event.

   Reliability stays best effort.  Stream frames may drop without
   retransmission, sequence numbers expose gaps and ordering follows
   the binding.  No credit or flow control exists beyond the binding.
   A value that must arrive reliably comes through a Request read or a
   bulk Transfer.

9. Historical Data and Transfers

9.1. Historical Data Frames

   A single recorded value travels as a 0x4 frame with the HISTORICAL
   flag set and normally a timestamp.  The flag marks the payload as
   "recorded data, not the present": a consumer MUST NOT treat such a
   frame as a current reading, and MUST NOT act on it as though it were
   current.  The frame joins a log under its own time and may face
   evaluation later.

9.2. Transfer Phases

   A backlog travels as a Transfer.  A Transfer MUST name a fully
   qualified address, with a group-addressed transfer ignored.  Its
   payload opens with a 16-bit transfer_id and a one-octet phase:

      +-------+-----------------------------------------------+
      | Phase | Body after transfer_id and phase              |
      +-------+-----------------------------------------------+
      | 0     | capability_id (16), count (32)                |
      | 1     | index (32), then octets                       |
      | 2     | count (32), crc32 (32)                        |
      | 3     | reason (8)                                    |
      +-------+-----------------------------------------------+

              Table 7: Transfer Phases

   The index marks a byte offset into the transfer data, counting from
   zero at the first octet of the first data chunk.  The count gives
   the total number of data octets rather than a record tally.  The
   octets form an opaque stream whose internal records the spec list
   defines.

   The sender chooses transfer_id for uniqueness across its own
   in-flight transfers.  It MUST NOT see reuse while its transfer stays
   active.  After completion, abort or timeout it MAY return to use,
   with a receiver having forgotten the transfer treating the
   identifier as new.

   Size and concurrency observe fixed bounds.  The protocol maximum
   stands at 16 MiB per transfer.  A receiver MUST refuse a Begin whose
   count passes its limit with error 0x0C, and MUST NOT allocate count
   octets up front: data accumulates as it arrives, with one
   maximum-size frame as the only guaranteed allocation.  At most one
   transfer stays in flight per sender and capability, so a second
   Begin during an active one meets refusal with error 0x06 Busy.  A
   receiver MUST also bound the total memory committed to transfers
   across all peers and capabilities, refusing a Begin with 0x0C when
   the bound would break.  A total of 32 MiB offers a sensible default,
   and an implementation choosing another value MUST document it.

9.3. Ordering and Gaps

   Data chunks MUST travel in increasing index order.  A receiver MAY
   hold a chunk arriving early, but MUST fail the transfer when a gap
   survives to the end or a chunk conflicts with octets already
   accepted at the same offset.  A chunk repeating octets already
   received, octet for octet, is ignored.  A chunk overlapping accepted
   octets with identical content is accepted with only the new octets
   kept, while an overlap with differing content fails the transfer,
   since the sender has supplied two versions of the same octet.

9.4. Completion

   A transfer reaches completion only with the End phase carrying a
   count matching the octets received and a matching crc32.  Until then
   the receiver holds the data without delivery.  On success the
   receiver answers with an empty Response whose correlation holds the
   transfer_id, and only then do the records emerge in one operation: a
   partial backlog MUST NOT appear as a partial history.  That response
   signals the sender it may discard its copy.

9.5. Checksum

   The crc32 follows CRC-32/ISO-HDLC as used by [RFC1952]: polynomial
   0x04C11DB7 in reflected form 0xEDB88320, initial value 0xFFFFFFFF,
   input and output reflected, final XOR 0xFFFFFFFF.  The result
   travels big-endian.  The CRC-32 of the nine ASCII octets "123456789"
   gives 0xCBF43926, and an implementation producing any other value
   holds the wrong variant.

9.6. Failure and Resume

   A receiver spotting a gap, a count mismatch or a checksum mismatch
   answers with an Error carrying the transfer_id as correlation, code
   0x0A and a 32-bit first_missing_offset.  The sender resumes from
   that offset under the same transfer_id with a fresh End, while the
   receiver retains its holdings so only the gap travels again.  An
   offset of zero means "start again", with an unable receiver sending
   zero.  A sender preferring a restart adopts a new transfer_id.

   Either side may send phase 3 (Abort), with the receiver then
   discarding everything held.

   Records arriving by transfer count as recorded data: a consumer
   MUST NOT treat them as current readings, and MUST NOT act on them as
   though they were current, whether or not the frames carried the
   HISTORICAL flag.

   Timeouts and cleanup bound buffer life.  A transfer seeing no Data
   for 30 seconds is abandoned by the receiver, which discards
   everything held and MAY send an Error with the transfer_id as
   correlation, code 0x0A and offset zero.  When an End stays
   unanswered the sender MAY resend it once after the same interval,
   with the receiver answering again since End is idempotent.  The
   buffer frees on completion, on abort and on timeout, and a transfer
   abandoned for a further 30 seconds leaves memory entirely.

   The CRC serves corruption handling rather than protection.  It
   catches accidental corruption and truncation.  It provides no
   signature, no sender authentication, and no barrier to recomputation
   by anyone able to inject frames.  Authentication and integrity
   against an adversary belong to the binding (Section 16).

10. Reliability

10.1. Sequence Numbers

   The sequence number occupies eight bits, with a separate counter
   for each destination address and an additional counter for the
   broadcast address.  Each counter starts at zero on boot, advances
   by one for every frame sent to that destination, and wraps from
   255 to zero.  Separate counters keep each receiver's stream
   contiguous when a sender addresses many devices, since a shared
   counter would interleave those streams with jumps resembling a
   wrap.  A reconnection within the same boot continues the
   counters, while a reboot resets every counter to zero, an event
   the boot_id identifies.

   A receiver maintains a 32-value window for each source, holding
   one window for unicast frames addressed to it and a separate
   window for broadcast frames from the same source, so the two
   streams filter independently.  A repeat falling inside a window
   is discarded.  At 50 frames per second the counter wraps every
   five seconds, and at 200 per second every 1.3 seconds, which
   confines the sequence to the role of a duplicate filter.

   Peer identity derives from the source address, while frames using
   SOURCE_OMITTED take their identity from the binding association
   itself -- the connection, link or characteristic handle --
   which remains stable for the lifetime of that association.
   Duplicate windows and correlation tables use that association
   identity as their key, so two associations count as two peers
   even when both omit the source.  SOURCE_OMITTED MUST NOT be used
   where the binding cannot supply a stable association identity.

   The boot_id travels only in the Introduction, and every other
   frame omits it.  A receiver stores the most recent boot_id for
   each source, and the window logic operates against that stored
   value.  An Introduction carrying a boot_id different from the
   stored one resets every window for that source before any
   further frame is judged.  A peer whose frames arrive before its
   Introduction is accepted with the boot id recorded as unknown,
   and the first Introduction then adopts that id while leaving the
   window intact.  When the Introduction following a reboot is
   lost, the first frames of the new boot may read as too old and
   fall away until a resynchronising frame is accepted, after which
   the window recovers and the next Introduction replaces the
   stale id.

10.2. Acknowledgements

   An acknowledgement (0x7) reports receipt and header parsing,
   carrying the acknowledged sequence and carrying no further
   state.

   A sender SHOULD NOT request an acknowledgement on a binding with
   reliable delivery, such as TCP, WebSocket or BLE indications.
   The mechanism serves datagram and radio transports.

   A receiver MUST answer ACK_REQ whenever the binding's flow
   control allows a reply, and where flow control withholds the
   reply the sender treats the frame as lost.

   An acknowledgement names exactly one sequence.  With at most 32
   frames in flight toward one destination, each outstanding frame
   holds a distinct sequence, so the sender pairs each
   acknowledgement with the single outstanding frame bearing that
   value and disregards an acknowledgement matching none.  An
   acknowledgement always covers a single frame, and with the
   window smaller than 256 a wrapped sequence stays unambiguous.

10.3. Duplicate Detection

   A receiver maintains one window for each stream described above.
   The window holds two values: hi, the sequence immediately past
   the highest accepted, and seen, a 32-bit map in which bit i
   records acceptance of (hi - 1 - i) mod 256.  A frame carrying
   sequence S enters the following decision:

      if no window exists yet:
          hi = (S + 1) mod 256; seen = 1; accept; done

      d = (S - hi) mod 256
      if d == 0: # the expected frame
          accept; hi = (hi + 1) mod 256;
          seen = ((seen << 1) | 1) & 0xFFFFFFFF
      elif d < 32: # ahead by 1..31: accept and jump
          # shift in a 64-bit intermediate: at d = 31 the result is 1
          accept; seen = (((uint64)seen << (d + 1)) | 1) & 0xFFFFFFFF;
          hi = (S + 1) mod 256
      elif d >= 224: # behind by 1..32
          back = 256 - d
          if seen & (1 << (back - 1)): duplicate
          else: accept as late; seen |= 1 << (back - 1)
      elif d < 128: # ahead by 32..127: resynchronise
          accept; hi = (S + 1) mod 256; seen = 1
      else: # behind by 33..128
          discard silently

   A duplicate MUST be discarded without executing anything, so a
   repeated command MUST NOT be applied twice.  When the duplicate
   carried ACK_REQ and the original was acknowledged, the receiver
   SHOULD acknowledge the duplicate again, since the duplicate
   ordinarily reflects a lost acknowledgement.

   A frame lagging the window by more than its span falls away
   silently as too old for use and possibly replayed.  A frame
   leading by 32 or more is accepted with the window resynchronised
   around it, preserving the source for the remainder of its boot.

10.4. Retransmission

   A retransmission repeats the identical frame: the sequence,
   correlation and payload match, together with the timestamp when
   the TIMESTAMP flag is set.

   A single retransmission is permitted, sent after the
   binding-defined timeout of approximately twice the expected
   round trip -- about 200 ms on a wired or Wi-Fi link and a
   second or more on radio.  When that attempt also goes
   unacknowledged, the sender reports the frame as unacknowledged
   to its own application.  It MUST NOT continue retrying.

10.5. Correlation

   A Request carries a 16-bit correlation chosen by the requester
   and unique among that requester's in-flight requests to that
   destination.  The requester MAY reuse the same value toward a
   different peer.  A Response or Error pairs with its outstanding
   request through (peer identity, correlation), and that pair
   already identifies the request under answer, so a Response
   carries no capability identifier.

   Simultaneous requests proceed independently, with up to 65,535
   outstanding toward one peer, each under its own correlation.
   Responses return in any order and pair by correlation.

   A requester MUST NOT reuse a value while its request remains
   outstanding.  Timeout remains the requester's own choice rather
   than a protocol timer, and on timeout the requester discards
   the entry and MAY reuse the value.  A Response or Error
   arriving with no outstanding request MUST be discarded silently
   and MUST NOT be answered with an Error.

   Reboot or lost connectivity clears the table.  A requester MUST
   discard every outstanding entry when a source's boot_id changes
   or the binding reports a disconnect, and MAY restart its
   numbering at zero, since the peer retains no per-request state
   between frames.

10.6. Ordering

   Ordering belongs to the binding: TCP and WebSocket preserve
   frame order, while a radio transport may reorder.  A receiver
   with ordering needs buffers by sequence.

10.7. Replay

   Replay defense sits outside this protocol.  The sequence wraps
   and accepts any value a sender -- including an attacker --
   supplies, so replay protection belongs to the binding's
   authentication.  A binding without peer authentication may be
   unsuitable for commands (Section 16).

11. Transport Bindings

11.1. Binding Requirements

   A binding describes how a frame maps onto its own transfer
   units, the largest frame it accepts, the delivery properties it
   guarantees, and its handling of a frame exceeding its capacity.
   A binding SHOULD state:

   *  the largest frame it can carry;

   *  whether it preserves order;

   *  whether it delivers reliably;

   *  whether it fragments, and how a receiver reassembles; and

   *  what integrity, authentication and confidentiality it provides.

   Every guarantee stays optional.  Each deployment selects the
   properties it depends upon and defines its response to their
   absence, a judgment belonging to the implementer.  A binding
   documenting its limits directly gives its users the clearest
   basis for that judgment.

   Frame boundaries come from the header length alone, with any
   fragmentation handled by the binding.  OGDP provides no
   fragmentation of its own.

   Resource limits.  A receiver MUST know its binding's maximum
   frame size before reading a length, and MUST reject without
   allocating any frame whose header plus payload would exceed it.
   The length field counts as untrusted input, and allocating from
   it before the octets arrive lets a peer exhaust memory.  A
   partial frame stalled past the binding's reassembly timeout --
   10 seconds is RECOMMENDED -- is discarded with its buffer
   freed.  An oversized frame receives error 0x0C when it arrives
   as a Request, Stream Open or Transfer with its correlation
   intact, and is discarded otherwise.

11.2. WebSocket

   The Sec-WebSocket-Protocol header carries the protocol name
   "ogdp.v1" [RFC6455].  Each binary message holds exactly one
   frame.  WebSocket fragmentation stays inside WebSocket: OGDP
   places a whole frame in each message, and the receiver parses
   messages independently.  A declared length beyond the message
   size marks the frame truncated.  The maximum frame is 65,558
   unless the implementation declares a lower one.

11.3. TCP

   The connection forms a byte stream without message boundaries
   [RFC9293].  The initiator sends the hello -- the four ASCII
   octets O, G, D, P (0x4F 0x47 0x44 0x50) followed by the version
   octet 0x01 -- immediately after establishment and before the
   first frame.  A receiver MUST discard bytes until a valid hello
   arrives, and MUST close the connection if the version is not 1.
   Frames then follow back to back, with the receiver reading 23
   octets of header, then length octets of payload, and repeating.
   Frames split and coalesce arbitrarily in transit.  The maximum
   frame is 65,558.

11.4. UDP

   Each datagram holds exactly one frame [RFC768], and every
   datagram opens with the five-octet hello, since the binding
   maintains no association to retain it.  A datagram whose first
   five octets fail the hello check, or whose version differs from
   1, is discarded.  The hello counts within the datagram size:
   1,452 octets of IP payload accommodate IPv6 headers inside a
   1,500-octet MTU, leaving a maximum frame of 1,447.  A datagram
   extending beyond the declared frame is malformed and discarded,
   while one shorter than the declared length is truncated and
   discarded silently.  Loss, duplication and reordering belong to
   normal operation, so a sender with delivery needs sets ACK_REQ.
   Fragmentation has no protocol-level form here, and IP fragments
   do not serve as one.

11.5. BLE GATT

   The binding uses the Generic Attribute Profile (GATT) of the
   Bluetooth Core Specification [BLUETOOTH], carried over
   Bluetooth Low Energy (BLE).  The service Universally Unique
   Identifier (UUID) is e03396d6-213d-4dd8-a44a-ee7c8a4fcf33,
   appearing in the advertisement of an advertising device and
   always present in the GATT table.  Two characteristics transport
   the frame byte stream:

      +------------------+----------------------------------------+
      | Characteristic   | UUID                                   |
      +------------------+----------------------------------------+
      | Device to engine | b6f8c9d6-f185-4c4c-a1c5-e866c89bcf42   |
      |                  | Notify; Indicate at the device's option|
      | Engine to device | 7706f3cc-b8dc-4cb1-9b57-3597e24b7cf2   |
      |                  | Write, Write Without Response          |
      +------------------+----------------------------------------+

              Table 8: BLE Characteristics

   A frame spans as many notifications or writes on its
   characteristic as needed, with the receiver reassembling from
   the header's length.  Frames share no characteristic
   concurrently: each frame completes before the next opens on
   that characteristic.  The 23-octet default MTU yields a 20-octet
   Attribute Protocol (ATT) payload, too small for the 23-octet
   header itself, while an MTU of 185 (182 usable) accommodates a
   useful frame.  Notifications favor throughput and indications
   provide per-frame confirmation.  The maximum frame is 4,096
   octets, bounding the reassembly buffer whatever a peer
   declares.  This specification fixes these three UUIDs
   permanently.

12. Error Handling

12.1. Codes

      +------+---------------------------------+---------------------+
      | Code | Meaning                         | Class               |
      +------+---------------------------------+---------------------+
      | 0x01 | Malformed frame                 | Permanent, frame    |
      | 0x02 | Reserved                        |                     |
      | 0x03 | Unknown capability              | Permanent           |
      | 0x04 | Bad payload                     | Permanent, payload  |
      | 0x05 | Unauthorised                    | Permanent           |
      | 0x06 | Busy                            | Retryable           |
      | 0x07 | Rate limited                    | Retryable, delayed  |
      | 0x08 | Not available                   | Transient           |
      | 0x09 | Reserved                         |                    |
      | 0x0A | Transfer incomplete or corrupt  | Retryable, resume   |
      | 0x0B | Not implemented                 | Permanent           |
      | 0x0C | Resource limit exceeded         | Permanent, smaller  |
      | 0xFF | Internal                        | Transient           |
      +------+---------------------------------+---------------------+

              Table 9: Error Codes

   An Error carries a 16-bit correlation with a one-octet code.
   Code 0x0A stands alone in appending a 32-bit
   first_missing_offset supporting transfer resumption
   (Section 9.6).

12.2. When to Send

   An Error answers only a frame bearing a correlation: 0x5, 0xB
   or 0xD, the three types whose sender awaits a reply.  A
   malformed Data frame, a stray data frame, or an unparseable
   header is discarded silently, since those carry no correlation
   to address and any reply would lack a destination.  An Error
   MUST NOT be answered with another Error.

12.3. Retryability

   The class guides retry judgment without directing it.  Each
   code carries a class answering a single question: whether
   repeating the same request could succeed.  A retryable class
   holds out that possibility, while a permanent class reports
   that success awaits a change in the peer.  Timing, repetition
   count and the retry decision itself stay outside the class:
   OGDP defines no backoff and no retry limit, leaving those
   choices to the requester.  The correlation rules of
   Section 10.5 bound the resulting bookkeeping, with a timed-out
   request forgotten and its late answer discarded.

13. The OGDP Registry

   The registry is a git repository.  Manufacturers write one YAML
   file per organization and one per type, and those YAML files are
   the source of truth.  The registry build converts the entries to
   JSON and serves that JSON from a stable URL.  The registry is
   normative for meaning and descriptive for bytes.  It operates
   separately from the IANA registries (Section 17).

13.1. Entry Contents

   Each entry holds the M-ID and T-ID as 16-bit integers, the name
   as a string, an optional description as a string, an optional
   documentation URL as a string, a status of active or
   deprecated, and a capability table with the following fields:

      id integer, 16 bits; the capability identifier.
      name string; a human label.
      description string; a human explanation of the capability
                    for controllers and tooltips: what it reports,
                    accepts, or when it triggers.
      direction enum: send, receive or both; who may initiate it,
                    descriptive only and never enforced.
      unicast_only boolean; true where a group-addressed request naming
                    the capability must be ignored.
      format enum: int8, uint8, int16, uint16, int32, uint32, int64,
                    uint64, float16, float32, float64, bool, text or
                    struct; the programming data type a consumer
                    decodes the payload into.  intN and uintN are
                    exact-width integers of N bits (ISO/IEC 9899
                    intN_t and uintN_t); float16, float32 and float64
                    are IEEE 754-2019 binary16, binary32 and binary64;
                    bool is one octet with 0 false and 1 true; text is
                    UTF-8 (RFC 3629); and struct is consumer-defined:
                    the octets may be anything and only the
                    manufacturer's documentation says more.  Multi-
                    octet values are big-endian (Section 4.7).  The
                    integer formats are int8 through uint64; the
                    numeric formats are the integer formats plus
                    float16, float32 and float64.
      unit string; numeric formats only; a UCUM code (ucum.org/ucum)
                    in the case-sensitive form, under the quantity
                    and unit model of ISO 80000-1: m/s, J, Cel and %
                    are examples, and 1 is the unity for
                    dimensionless values and counts.
      scale integer; integer formats only; the power of ten to
                    apply, so 2 means the value is in hundredths.
      range array of two numbers; numeric formats only; valid
                    bounds, for validation and display.
      enum map of value to label; integer formats only and optional;
                    a label for each discrete value: an enumeration
                    is an integer format with an enum map.
      max_hz integer; streams only; the highest rate the device
                    will deliver.
      timestamp string; only when the TIMESTAMP flag is set; the
                    epoch and unit of the 48-bit value, optionally
                    with a resolution.

   The entry places no limit on capability payloads.  It documents
   how a consumer may interpret each payload, while an
   undocumented payload remains valid and travels as opaque octets
   reported as received: a capability may convey a number, a
   string, a serialized record or an image, with the protocol
   bounding only its size.

   A capability with a signed payload defines its key material and
   verification rules in the documentation at doc_url.  This
   protocol standardises neither element and leaves the payload
   uninspected.

   A device MUST NOT set the TIMESTAMP flag unless its type's
   entry declares the epoch and unit of the value; a resolution MAY
   also be declared.  That declaration serves the consumer, since
   OGDP itself leaves every timestamp uninterpreted and guarantees
   nothing about a device's clock (Section 4.6).

13.2. Allocation

   Manufacturer numbers issue by pull request.  The value 0x0000
   serves as the wildcard and remains unallocated, 0xFF00 to 0xFFFE
   await unregistered devices, and 0xFFFF stays reserved, leaving
   65,279 assignable values.  Type numbers from 0x0001 to 0xFFFF
   belong to each manufacturer for assignment across its products
   without sharing between products.  Capability numbers likewise
   belong to the manufacturer, apart from 0x0000 to 0x000F, which
   this protocol reserves.

   Each product's entry assigns its own capability identifiers.  A
   manufacturer seeking fleet-wide commands assigns the same
   identifier with the same payload in each of its products'
   entries.  The protocol leaves that alignment to the
   manufacturer, and a device without a named identifier passes
   over a group-addressed frame naming it.

   A device running under a controller-assigned M-ID and T-ID is
   interpreted through the controller's mapping.  The registry
   entry matching the assigned pair may describe a different
   product, and the protocol provides no path back to the
   configured pair; that record lives with the controller.

13.3. Deprecation

   Allocation is permanent.  A withdrawn type receives the
   deprecated mark and stays addressable, preserving the reference
   of any saved rule or log row naming it.

13.4. Offline Operation

   A device without a registry entry for its type remains
   operational: it announces its capabilities and accepts engine
   addressing, with interpretation awaiting the consumer's import
   of the spec list.  That degraded interpretation is the intended
   behavior.

13.5. The OGDP Compliant Mark

   A product becomes OGDP Compliant upon entry of its (M-ID, T-ID)
   pair in the registry, and the entry constitutes the grant.  The
   registry admits pairs under its own admission rules calling for
   evidence of conformance to Section 14, with the form of that
   evidence defined by the registry rather than the protocol.

   The mark belongs exclusively to entered products.  A device with
   a manufacturer number in 0xFF00 to 0xFFFE, and any product whose
   pair is absent from the registry, may not apply the term OGDP
   Compliant, or an abbreviation of it, to product markings,
   packaging, advertising, documentation or a spec list.  The term
   records registration rather than behavior, so even a fully
   conforming unregistered device remains outside its use.

   Implementing OGDP stands apart from the mark and requires no
   permission.  A device conforming to Section 14 MAY be described
   as implementing OGDP, as speaking OGDP or as an OGDP device,
   with this document granting no trademark license beyond that
   descriptive use.  The claim attaches to the configured pair
   rather than the address in force, so a registered product
   temporarily reassigned into the unregistered range
   (Section 3.4) retains it, since assignment affects addressing
   only.  The registry operator administers the mark.

14. Conformance

   Conformance is defined per role, with each clause below framed
   for testing.

14.1. Device

   A conforming device:

   *  emits and parses the 23-octet header with big-endian fields and
      the bit order of Section 4.7;

   *  accepts frames matching its address by the predicate of Section
      3.2 and ignores every frame that does not;

   *  sends an Introduction before any other frame after boot, and an
      Announcement within two seconds or on request to capability
      0x0000;

   *  answers every Request addressed to it individually with a
      Response or an Error; a group-addressed Request is not answered,
      except capability 0x0000 (Section 5.15);

   *  discards a duplicate without executing it; and

   *  implements capability 0x0000 and the address assignment
      capabilities 0x0001 and 0x0002; it MAY expose no capability
      of its own.

14.2. Engine

   A conforming engine:

   *  builds addresses and parses the header as above;

   *  handles Introduction and Announcement idempotently, including a
      repeat after reconnection;

   *  implements Data, Request, Response and Error;

   *  retains a capability list across a disconnect; and

   *  discards an unparseable frame silently.

14.3. Binding

   A binding conforms by carrying frames as Section 11.1 describes
   and applying the protocol name as specified for it.  Transport
   properties of order, delivery, integrity, authentication and
   confidentiality sit outside conformance: OGDP requests none and
   excludes none.  A binding SHOULD say which ones it provides,
   leaving the choice of a binding without a given guarantee --
   and responsibility for that choice -- with the implementer.

14.4. Relay

   An optional relay conforms by forwarding frames with header
   fields untouched, preserving order per source, and declining to
   answer on any device's behalf.  A component rewriting addresses
   operates as a proxy rather than a relay, outside the scope of
   this description.

14.5. Optional Features

   Optionality attaches to message types, with the required
   response to an unimplemented type fixed by the type itself:

      +------------+-----------------------------------------------+
      | Type       | If the receiver does not implement it         |
      +------------+-----------------------------------------------+
      | 0x9        | ignore                                        |
      | 0xB        | answer 0x0B Not implemented                   |
      | 0xD        | answer 0x0B with transfer_id as correlation   |
      | all others | mandatory                                     |
      +------------+-----------------------------------------------+

              Table 10: Optional Features

   A sender opening a stream or starting a transfer thus learns
   promptly when the feature is absent.  These three exhaust the
   protocol's optional features: every other message type belongs
   in every conforming receiver, with no defined refusal.

14.6. Conformance and the Mark

   Each clause in this section describes a technical property open
   to direct testing.  A device satisfying them conforms with or
   without registration, and an unregistered device using 0xFF00
   to 0xFFFE conforms on the same terms.  The OGDP Compliant mark
   forms a narrower administrative claim: the registry entry
   (Section 13.5) alone grants it and alters no clause above.

15. Implementation Guidance

   This section is informative, collecting the defects implementers
   introduce most often, ordered by frequency in review.

15.1. Parsing

   Parsing starts with the first octet.  A version other than 1
   marks the frame as outside version 1, leaving handling to the
   implementation, with discarding as the safe handling.  Type 0x0
   is invalid.  The flags come next, followed by a forward walk
   where a struct overlay succeeds because each field occupies a
   fixed offset with none optional.  The timestamp follows the same
   rule as six octets at offset 17, with the TIMESTAMP flag read
   earlier indicating whether those octets carry a time.

   The length earns trust only with the arrival of its payload.  A
   frame completes upon consumption of 23 + length octets, and
   anything shorter counts as truncated and is discarded without
   reply.

15.2. Device State Machine

   boot -> introduce -> announce -> operate -> (unavailable | silence)

   From operate, a device announces again on request or after a
   capability change and continues operating.  A reboot returns to
   boot with a new boot_id and sequence zero.

15.3. Engine State Machine

   per source:

   unknown -> introduced (0x1) -> announced (0x2) -> tracked
   tracked -> stale (binding timeout) -> tracked (0x1 again)
   tracked -> forgotten (operator or binding policy)

   A change of boot_id returns the source to introduced and resets
   sequence and duplicate state.

15.4. Common Defects

   Address matching.  A zero field read as a literal value leads a
   device to reject a type-wide command.  Exercise all four forms
   in testing.

   Bit order.  The version read from the low nibble comes out
   wrong.  The version occupies bits 7-4.

   Endianness.  A length or timestamp written little-endian breaks
   parsing.  Every multi-octet field travels big-endian.

   Duplicate execution.  A command applied before the sequence
   window check runs twice.  Consult the window first and execute
   second.

   Group replies.  An answered group Request multiplies into a
   storm.  Capability 0x0000 alone receives an answer, and only
   over unicast.

   Transfer completion.  Records delivered before checksum
   verification reach the application early.  Retain everything
   until End validates.

16. Security Considerations

16.1. Threat Model

   Four threats shape the analysis, each calling for its own
   handling.

   Spoofing.  A participant assumes another identity.  A shared
   medium allows forgery of any frame, while a point-to-point link
   identifies the peer through the binding.

   Injection and replay.  A captured frame returns to the wire, or
   a fabricated frame joins it.  Replay defense is absent from
   this protocol (Section 10.7), as is protocol-level integrity.

   Eavesdropping.  An unencrypted binding exposes every frame to
   observation on the medium.

   Misuse.  A legitimate peer issues a command beyond its
   permission, or one reaching a whole class of devices.

16.2. What a Binding States

   Security resides with the binding.  This protocol negotiates no
   security properties and carries no signature.  This section
   follows the guidance of [RFC3552].

      +-------------+------------------------------------------------+
      | Binding     | What it typically provides                     |
      +-------------+------------------------------------------------+
      | wss         | TLS with server authentication; client         |
      |             | authentication where devices are addressed     |
      |             | individually                                   |
      | BLE GATT    | LE Secure Connections with bonding; an         |
      |             | unbonded link is unauthenticated               |
      | UDP / radio | a channel layer such as Noise or DTLS, or a    |
      |             | pre-shared key; a bare datagram provides       |
      |             | nothing                                        |
      +-------------+------------------------------------------------+

              Table 11: Binding Security Expectations

   A binding SHOULD document each of integrity, authentication,
   confidentiality and authorization with whether it provides the
   property and how.  Binding selection rests with the implementer:
   the protocol has no means to detect an unauthenticated medium
   or to judge a peer's entitlement to a capability, and makes no
   attempt to do so.  The limits of a binding form a risk for the
   implementer accepting them, and plain statement of those limits
   is the most valuable service that binding's documentation
   provides.  No element here constrains the binding.

16.3. What OGDP Does Not Provide

   The frame carries no signature as a deliberate design choice.  A
   signature would add 64 octets to every signed frame, demand a
   key per unit with a distribution problem for the registry, and
   still leave unproven whether a human acted, whether the unit
   remained uncloned, or whether the frame traveled only once.

   A manufacturer with signing needs defines a capability carrying
   the signature inside its payload.  This protocol transports
   those octets opaquely, and the consumer verifies them against
   the key published in the spec entry.

   Confidentiality rests with the binding, and a frame on an
   unencrypted medium is readable by anyone present there.

   Authorization lies outside OGDP.  Which peers may command each
   capability, and the policy behind each grant, belong to the
   deployment, whether it allows broadly, refuses broadly, or
   judges case by case.  The protocol observes none of that
   deliberation and checks none of its outcomes.

   OGDP leaves address assignment unauthenticated.  Any peer on the
   binding may issue 0x0001 or 0x0002 except where the
   implementation or the binding blocks it.  A deployment with
   protection needs draws that protection from the binding or from
   a manufacturer mechanism, outside protocol processing.

   The consequences run deep.  A single frame from any peer on the
   binding reassigns a device to another unregistered M-ID or T-ID,
   or releases it to its configured values.  Assigned values come
   only from the unregistered range (Section 3.4), so the identity
   of a registered product cannot be borrowed.  The change escapes
   detection, the device falls silent at its former address, and two
   devices may end up sharing an address.  Prevention lies with an
   authenticated binding, a manufacturer mechanism, or both, and a
   deployment without that protection carries the resulting risk.

   An unauthenticated binding may be unsuitable for commands, since
   the device has no basis to separate a legitimate peer's command
   from an injected one.  An implementation MAY require an
   authenticated binding before it accepts commands, selecting
   which capabilities that rule covers, and SHOULD document the
   choice.  The decision belongs to the deployment, beyond protocol
   enforcement.

16.4. Group Addressing

   Group-addressed commands amplify the effect: a single injected
   frame may alter a whole class of devices, with the device unable
   to determine whether its binding authenticated the sender.  That
   exposure follows from the design.  Each deployment decides for
   itself whether and how to authenticate its binding, outside
   protocol scope.  A capability judged unsafe by its manufacturer
   even on an authenticated transport carries the unicast-only
   declaration, and the device refuses any group-addressed request
   naming it.

   Enforcement of binding guarantees lies beyond OGDP, which
   neither enforces nor observes them.

   Authentication confers no permission.  A peer's identity, with
   whatever assurances the transport adds, says nothing about the
   capabilities open to that peer.  OGDP defines no permission
   model and renders no grant, leaving each device's allowance to
   its implementer for decision and enforcement outside the
   protocol.

17. IANA Considerations

   This document requests no IANA actions.  The number spaces it
   defines -- M-IDs, T-IDs, message types and transfer phases --
   remain under the OGDP registry described in Section 13,
   governed by the policy stated there, rather than as IANA
   registries.

   The WebSocket subprotocol name ogdp.v1 belongs to the WebSocket
   Subprotocol Name Registry established by [RFC6455].  That
   registry already exists with no action requested here, and
   registration would follow adoption of this document.

   A future version brought to the IETF would require registries
   for Manufacturer Numbers (16-bit, First Come First Served),
   Message Types (4-bit and extended 8-bit, Specification
   Required) and Transfer Phases (8-bit, Specification Required),
   with [RFC8126] as their reference.

18. References

18.1. Normative References

   [RFC1952]  Deutsch, P., "GZIP file format specification version 4.3",
              RFC 1952, DOI 10.17487/RFC1952, May 1996,
              <https://www.rfc-editor.org/info/rfc1952>.

   [RFC2119]  Bradner, S., "Key words for use in RFCs to Indicate
              Requirement Levels", BCP 14, RFC 2119,
              DOI 10.17487/RFC2119, March 1997,
              <https://www.rfc-editor.org/info/rfc2119>.

   [RFC3552]  Rescorla, E., Ed., and B. Korver, "Guidelines for
              Writing RFC Text on Security Considerations", BCP 72,
              RFC 3552, DOI 10.17487/RFC3552, July 2003,
              <https://www.rfc-editor.org/info/rfc3552>.

   [RFC5234]  Crocker, D., Ed., and P. Overell, "Augmented BNF for
              Syntax Specifications: ABNF", STD 68, RFC 5234,
              DOI 10.17487/RFC5234, January 2008,
              <https://www.rfc-editor.org/info/rfc5234>.

   [RFC8174]  Leiba, B., "Ambiguity of Uppercase vs Lowercase in RFC
              2119 Key Words", BCP 14, RFC 8174, DOI 10.17487/RFC8174,
              May 2017, <https://www.rfc-editor.org/info/rfc8174>.

18.2. Informative References

   [RFC768]   Postel, J., "User Datagram Protocol", STD 6, RFC 768,
              DOI 10.17487/RFC768, August 1980,
              <https://www.rfc-editor.org/info/rfc768>.

   [RFC6455]  Fette, I. and A. Melnikov, "The WebSocket Protocol",
              RFC 6455, DOI 10.17487/RFC6455, December 2011,
              <https://www.rfc-editor.org/info/rfc6455>.

   [RFC8126]  Cotton, M., Leiba, B., and T. Narten, "Guidelines for
              Writing an IANA Considerations Section in RFCs", BCP 26,
              RFC 8126, DOI 10.17487/RFC8126, June 2017,
              <https://www.rfc-editor.org/info/rfc8126>.

   [RFC9293]  Eddy, W., Ed., "Transmission Control Protocol (TCP)",
              STD 7, RFC 9293, DOI 10.17487/RFC9293, August 2022,
              <https://www.rfc-editor.org/info/rfc9293>.

   [BLUETOOTH] Bluetooth SIG, "Bluetooth Core Specification", version
              5.4 or later, 2023.

Appendix A. Frame Grammar (ABNF)

   The following grammar uses the core rules of [RFC5234]. OCTET is a
   single octet; a numeric prefix is ABNF's exact repetition, so 2OCTET
   is two octets and the first is the most significant.

   ogdp-frame = header payload
   header = first-octet flags sequence destination source length
            timestamp
   first-octet = OCTET
   flags = OCTET
   sequence = OCTET
   destination = address
   source = address
   address = 6OCTET
   length = 2OCTET
   timestamp = 6OCTET
   payload = *OCTET

   ; The timestamp is always present and never optional: six octets
   ; at offset 17.  The TIMESTAMP flag says whether they carry a
   ; time; when it is clear they MUST be zeros.  "length" is the
   ; number of octets in "payload" and counts nothing else.

   introduction = boot-id follows
   boot-id = 4OCTET
   follows = OCTET

   announcement = capability-count *(capability-id)
   capability-count = 2OCTET

   data = capability-id *OCTET
   request = capability-id correlation *OCTET
   response = correlation *OCTET
   acknowledgement = OCTET
   error = correlation error-code [first-missing-offset]
   capability-update = announcement
   keep-alive = ""
   unavailable = reason
   stream-open = capability-id correlation rate
   stream-close = capability-id reason
   transfer = transfer-id phase transfer-body
   assign = assign-flags *assign-value
   assign-flags = OCTET
   assign-value = 2OCTET
   release = ""

   capability-id = 2OCTET
   correlation = 2OCTET
   error-code = OCTET
   first-missing-offset = 4OCTET
   rate = 2OCTET
   reason = OCTET
   transfer-id = 2OCTET
   phase = OCTET

   ; error carries first-missing-offset only when error-code is
   ; 0x0A, and is then that offset; for every other code the Error
   ; ends after the code.  ABNF cannot express that dependency
   ; (Section 5.8).  capability-update has the same payload as
   ; announcement and replaces the previous list.  keep-alive and
   ; release have empty payloads.

   transfer-body = begin / chunk / end / abort
   begin = capability-id 4OCTET
   chunk = 4OCTET *OCTET
   end = 4OCTET 4OCTET
   abort = OCTET

   ; transfer-body is selected by phase: 0 begin, 1 chunk, 2 end,
   ; 3 abort.  ABNF cannot express that dependency; an
   ; implementation MUST branch on phase before parsing the body.

Appendix B. Test Vectors

   Each vector runs without a peer and checks one behavior.  Any
   deviation from the stated outcome breaks interoperability.

   B.1.  Parse an Introduction

   Frame (28 octets), hexadecimal:

      11 00 00 00 00 00 00 00 00 00 01 00 01 00 01 00 05 00 00 00 00 00
      00 00 00 00 01 01

   Interpretation: version 1, type 0x1, flags 0, sequence 0, destination
   broadcast, source 0001 0001 0001, length 5, TIMESTAMP clear so the
   field is zeros, boot_id 1, announcement_follows 1.

   B.2.  Address Matching

   Device address 0001 0002 0003.

      destination 0001 0002 0003  accepted
      destination 0001 0002 0000  accepted (type-wide)
      destination 0001 0000 0000  accepted (manufacturer-wide)
      destination 0000 0000 0000  accepted (broadcast)
      destination 0002 0002 0003  rejected

   B.3.  Announcement Deduplication

   A 0x2 frame whose payload is

      00 04 00 01 00 02 00 02 00 00

   The payload declares four identifiers: 1, 2, 2, 0.  The stored list
   is {1, 2}, with the repeated entry collapsed and 0x0000 discarded.

   B.4.  Duplicate Frame

   When two frames arrive from one source sharing one sequence and
   both sit inside the window, the second is dropped without action.
   A repeated ACK_REQ still earns a fresh acknowledgement.

   B.5.  Sequence Wrap

   A source sending 255 and then 0 within one boot exercises the wrap.
   The receiver accepts both frames and moves the window forward
   across the boundary.

   B.6.  Transfer Checksum Failure

   This case sends an End phase whose crc32 does not match the octets
   actually received.  The receiver reports Error with correlation set
   to the transfer_id, code 0x0A and a 32-bit first_missing_offset
   pointing at the first byte still missing, and passes nothing to the
   application.

   B.7.  Unregistered Device and the Wildcard Rule

   FF00 8001 1234 reaches that device directly when used as the
   destination.  The form 0000 8001 1234 never appears on the wire,
   because a manufacturer wildcard needs a device wildcard alongside
   it.  The form 0000 8001 0000 reaches every device of type 8001,
   regardless of M-ID.

   B.8.  Truncated Frame

   The frame declares length 20 while only 12 octets arrive.  The
   receiver drops it quietly and sends no error in reply.

   B.9.  Duplicate Inside the Window

   After 98, 99 and 100 arrive in order, 98 arrives once more.  The
   repeat is a duplicate, so the receiver drops it without acting, yet
   repeats the acknowledgement when ACK_REQ was set.

   B.10.  Late Arrival Inside the Window

   With 100 and 102 already accepted, 101 arrives out of order.  The
   receiver takes it as a late frame and marks it, without counting a
   fresh advance.

   B.11.  Too Old

   Once reception has reached 140, a frame numbered 100 falls more
   than 32 behind.  The receiver discards it without further action.

   B.12.  Resynchronisation

   Arrival of 100 followed by 140 moves the window straight to 140.
   Both frames stand accepted, while 101 through 139 count as lost.

   B.13.  Correlation Reuse After Timeout

   After correlation 7 expires, a fresh Request takes up 7 again.  The
   new exchange proceeds normally, and any belated Response for the
   earlier exchange is thrown away.

   B.14.  Assign M-ID and T-ID

   The vectors in this group isolate the capability payload for
   clarity.  On the wire a full Request prefixes a capability
   identifier and a correlation identifier (Section 5.5), here
   capability 0x0001 with any correlation value.

   A Request to capability 0x0001 at a fully qualified address carries
   03 FF 01 00 03.  With flags 3 the payload assigns both parts, M-ID
   0xFF01 alongside T-ID 3.  The device replies with an empty Response
   and sources every later frame of this boot from the new values.

   B.15.  Assign a Reserved Value

   When the same request names an M-ID outside the unregistered
   range -- 0x0002, for instance, whether allocated or otherwise --
   the device returns error 0x04 and keeps its current address, since
   assignment stays inside the unregistered range.

   B.16.  Release an Assignment

   A Request to capability 0x0002 with no payload releases the
   assignment.  The device answers with an empty Response and resumes
   its configured M-ID and T-ID.

   B.17.  Parse a Request

   Frame (27 octets), hexadecimal:

      15 00 00 00 01 00 01 00 02 00 01 00 01 00 01 00 04 00 00 00 00 00
      00 01 02 00 07

   Interpretation: version 1, type 0x5, flags 0, sequence 0, destination
   0001 0001 0002, source 0001 0001 0001, length 4, TIMESTAMP clear so
   the field is zeros, capability 0x0102, correlation 7.  The first
   octet is 0x15, so swapping the version and message-type nibbles
   yields 0x51 and fails to parse: an implementation that reads them in
   the wrong order is caught by this vector, which the symmetrical 0x11
   of B.1 cannot do.

Appendix C. Worked Example

   An engine finds the devices on its network, takes a single reading
   and then commands every device sharing one type.

   1.  The engine broadcasts a Request to capability 0x0000:

          destination 0000 0000 0000
          source      its own address
          type        0x5
          payload     0000 0007 (capability 0, correlation 7)

   2.  Every device answers unicast with a 0x2 announcement.  Suppose
       one device answers with capabilities {0x0101, 0x0102}.

   3.  The engine imports the spec list for that device's type.  It
       learns what capability 0x0101 does on that type -- say, an
       "identify" command -- and that 0x0102 is an integer reading.

   4.  It reads the reading: a 0x5 to capability 0x0102 with a new
       correlation.  The device answers 0x6 with the same correlation
       and four octets.

   5.  It commands every device of the type: a 0x5 addressed to MMMM
       TTTT 0000 naming capability 0x0101.  No device answers; each
       applies it or ignores it.

Appendix D. Changes since draft-ogdp-protocol-04

   RFC Editor: remove this appendix before publication.

   Revision -05.  The fifth review round introduced
   controller-assigned addressing.

   *  Capability IDs 0x0000 to 0x000F belong to the protocol itself.
      0x0001 assigns manufacturer and/or type while 0x0002 releases
      that assignment; devices MUST implement both.

   *  Assigned values come from the unregistered range -- manufacturer
      0xFF00 to 0xFFFE, never a registered manufacturer -- so no
      controller can impersonate a registered product.  The device
      uses them in its source address and others use them in the
      destination; they last until the device next enters Boot,
      release or reassignment, and change addressing only.

   *  Assignment stays unauthenticated by design, and meaning under
      an assigned pair follows the controller's mapping rather than
      the registry's.

   The sixth review round, likewise folded into -05, made the changes
   below.

   *  A completed transfer earns a positive acknowledgement: the
      receiver answers End with an empty Response whose correlation
      equals the transfer_id, signalling the sender that it may
      discard its copy.

   *  Transfers pick up where they stopped rather than restarting.
      Code 0x0A carries a 32-bit first_missing_offset, and the sender
      resumes from that point under the same transfer_id; zero means
      begin the transfer again.

   *  Sequence counters run per destination address, with one more
      for broadcast, rather than a single global count.  A receiver
      holds two windows per source, one for unicast sent to it and
      one for broadcast traffic.  A global counter would leap on a
      shared medium and read as behind.

   *  The duplicate pseudocode adds an explicit no-window path that
      accepts the frame and stops, and stops reading a boot id with
      no frame to take one from; boot identity comes only from the
      Introduction.

   *  Capability 0x0000 takes an optional 16-bit maximum
      announcement delay in its request payload, which keeps
      broadcast discovery from building into a storm.  A Request
      for 0x0000 draws an Announcement rather than a Response,
      as Section 5.5 states.

   *  Stream Open, Stream Close and Transfer MUST carry a fully
      qualified address; their group-addressed forms are ignored.

   *  The version field never reports error 0x02, since an unknown
      version gives no trustworthy correlation; such frames fall
      away silently and 0x02 stays reserved.  Appendix B adds a
      Request vector opening with 0x15, since the symmetrical 0x11
      in B.1 cannot expose a swapped version and type nibble.
      Figure 2 labels its columns 7 to 0, following the least-
      significant-bit convention that places the version at bits 7
      to 4.

   *  An Introduction MUST include a source address, letting a
      receiver select the matching spec list.

   *  Stream and transfer prose now uses neutral wording instead of
      the engine terms "live presence" and "live rule", and the CRC32
      treatment cites the check value 0xCBF43926 for "123456789".

   The seventh review round, likewise folded into -05, made the
   changes below.

   *  The unregistered range stands as a legitimate space, not a
      staging state.  The "development, evaluation or a pilot only,
      never sold" limit is withdrawn, so an enthusiast design, a
      short run or a prototype taken to a game may be sold and used
      unregistered.  The T-ID and the D-ID remain the manufacturer's
      own choice under any scheme it prefers, with neither value
      required to be random, sequential or allocated in a set way.
      Collision risk is unchanged: a shared address stays
      undetectable, and an operator still clears a collision by
      changing one address.

   *  "OGDP Compliant" means (Section 13.5) the claim of a product
      whose (M-ID, T-ID) pair appears in the registry.  Unregistered
      products MUST NOT use it; calling a device an OGDP
      implementation makes no such claim and stays permitted.

   The eighth review round, likewise folded into -05, made the change
   below.

   *  The header holds fixed at 23 octets with no optional field.
      The six timestamp octets always occupy offset 17 and the
      payload always starts at offset 23, so the layout stays
      constant.  The TIMESTAMP flag remains: it records whether the
      six octets hold a time, preserving zero as time zero, and when
      the flag is clear the field MUST be zeros.

   The ninth review round, likewise folded into -05, made the changes
   below.

   *  Version handling carries no prescription now.  A frame
      claiming a version other than 1 falls outside version 1,
      and each receiver decides its own response; no error goes
      out either way, since an unknown layout cannot locate a
      correlation.  Section 15.1 offers the same guidance as advice.

   *  The three address fields carry the names M-ID, T-ID and D-ID
      everywhere, as defined in Section 1.5, and the reserved-values
      table follows the same naming.

   *  Message type 0xE appears as Reserved in Section 4.2,
      matching the Reserved marking Section 5 already carried.

   Revision -04.  The fourth review round settled the points below.

   *  The unregistered example in B.7 shows FF00 rather than the
      reserved FFFF.

   *  Correlation and duplicate state key off the peer identity of
      Section 10.1, binding association included when SOURCE_OMITTED
      applies; "per source" reads as "per peer" throughout.

   *  Error 0x05 gains its completed class description.

   *  Optional features define a single behavior for each message
      type; silent ignoring and answering 0x0B no longer stand as
      alternatives.

   *  The terms fully qualified address and partially qualified
      address are defined for their use in Section 3.

   Revision -03.  The third review round settled the points below.

   *  0x0000 serves as a wildcard in every field and never stands
      as a device's own value.  Unregistered devices take
      manufacturer 0xFF00 to 0xFFFE, held permanently out of
      allocation, so an unregistered address can never collide
      later with a registered one.  Destination shapes pairing a
      wildcard manufacturer or type with a device field require
      a wildcard device as well, and the type-only shape 0000
      TTTT 0000 is defined.

   *  The timestamp keeps its six-octet field while dropping clock
      semantics: time_origin and boot_wall_ms leave the
      Introduction.  The spec list declares the epoch and unit, and
      may add a resolution, while OGDP itself promises nothing for
      accuracy, synchronization, monotonicity or comparability.

   *  BLE fixes the service and both characteristic UUIDs, keeping
      the device-to-engine and engine-to-device split.

   Revision -02.  The second review round settled the points below;
   none of them adds protocol duties or assigns a capability meaning.

   *  The manufacturer field turned literal, letting unregistered
      devices carry an individual address.  Work superseded by -03,
      which brings back the wildcard and reserves a manufacturer
      range for unregistered devices instead.

   *  Capability identifiers no longer scope by address.  Any
      capability may accompany any addressing, and a device missing
      that capability ignores a group-addressed frame naming it.  The
      0x09 error is withdrawn.

   *  A reserved flag bit draws no action and never counts as
      malformed.

   *  An announcement with length disagreeing with its count falls
      away silently, since it carries no correlation.

   *  Peer identity, and with it duplicate and correlation state,
      becomes the binding association when SOURCE_OMITTED applies.
      boot_id persists per peer for use on later frames, and the
      initial-frame case is defined.  The 32-bit shift at d = 31
      runs through a 64-bit intermediate.

   *  Transfers observe an aggregate memory bound plus the per-
      transfer and per-capability limits.

   *  The hello is fixed byte for byte, and on UDP it leads every
      datagram; the UDP maximum frame becomes 1,447.

   *  Optional features specify an answer per type, including a
      positive 0x0B for an unsupported Transfer.

   Revision -01.  The first review round settled the points below.
   It adds no protocol duty, no message type and no capability
   meaning.

   *  Duplicate detection follows a precise algorithm for out-of-
      order, late, too-old and resynchronising frames, with
      acknowledgement matching defined.

   *  Correlation lifecycle covers simultaneous requests, out-of-
      order responses, timeout, reuse, reboot and lost connectivity,
      and a Response carries no capability identifier.

   *  Unregistered devices use type 0x8000 to 0xFFFF with a random
      device number; allocation stays administrative only.
      (Revised by -03: unregistered devices take manufacturer 0xFF00
      to 0xFFFE, and the type range no longer applies.  Further
      revised by the seventh round in -05: the device number need
      not be random.)

   *  Transfers carry a 16 MiB maximum, one per sender and
      capability, with timeouts and cleanup, rules for overlapping
      chunks and transfer identifier reuse, plus the explicit point
      that the CRC provides no security.

   *  Bindings declare a maximum frame size, whether they fragment
      and how they reassemble; receivers may not allocate from an
      untrusted length, and oversized plus incomplete frames receive
      defined handling.

   *  Security prose separates binding behavior from protocol
      behavior, notes that OGDP defines no authorization, and moves
      actuator and group-command restrictions into implementation
      guidance.

   *  Editorial: conformance aligns group-addressed Requests, the
      announcement length must match its count, SOURCE_OMITTED stays
      forbidden for relayed or multiplexed devices, keep-alive gains
      its rationale, extended type allocation stands confirmed as
      deliberate, and version evolution is stated.

Acknowledgements

   The addressing draws on CANopen, whose node identifiers and
   function codes motivate the separation of address from message
   type, and on the registry economics of pid.codes.  The compact
   fixed message set follows the practice of MAVLink for drone
   telemetry and of CTAP2, the client-to-authenticator protocol for
   passkeys.

Authors' Addresses
   Email: 20175889+odskee@users.noreply.github.com
