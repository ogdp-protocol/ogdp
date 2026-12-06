Internet-Draft                                            OGDP Project
Intended status: Informational                               OGDP Editor
Expires: 5 June 2027                                     5 December 2026

                  Open General Device Protocol (OGDP)
                         draft-ogdp-protocol-05

Abstract

   This document specifies the Open General Device Protocol (OGDP), a
   transport-independent message protocol for exchanging device data
   between devices and the applications that control them.  OGDP carries
   device identity, addressing, duplicate detection and opaque
   payloads.  It does not define the meaning of any payload: that is
   published separately
   by each manufacturer in a machine-readable specification entry.  The
   protocol is intended for constrained devices, links that lose and
   reorder frames, and deployments in which no central server is
   reachable.

Status of This Memo

   This document is an independent draft prepared in the style of an
   Internet-Draft.  It has not been submitted to the IETF and is not an
   IETF document.  It is published for review and implementation.

   This document is a working specification.  Discussion of its content
   should be directed to the editor.

   This Internet-Draft is submitted in full conformance with the
   provisions of BCP 78 and BCP 79, save that this version is not an
   IETF submission; its licensing is stated in the Copyright Notice.

   Internet-Drafts are working documents of the Internet Engineering
   Task Force (IETF).  Note that other groups may also distribute working
   documents as Internet-Drafts.  The list of current Internet-Drafts is
   at https://datatracker.ietf.org/drafts/current/.

   Internet-Drafts are draft documents valid for a maximum of six months
   and may be updated, replaced, or obsoleted by other documents at any
   time.  It is inappropriate to use Internet-Drafts as reference
   material or to cite them other than as "work in progress."

Copyright Notice

   Copyright (c) 2026 The OGDP Authors.

   This document is licensed under the Creative Commons Attribution 4.0
   International licence (CC BY 4.0).

   Implementing the protocol requires no licence and no royalty.  The
   authors commit to a royalty-free licence for any patent claim they
   hold that is necessary to implement this specification.  The protocol
   name may be used to describe a conforming implementation without
   permission; no certification, conformance mark or trademark licence
   is implied.

   Reference code published alongside this specification is licensed
   under the Apache License 2.0, and registry data under CC0 1.0.

   If this document is submitted to the IETF, the IETF Trust legal
   provisions apply to the submitted version instead of the above.

Table of Contents

   Generated when the document is rendered.

1. Introduction

1.1. Scope

   OGDP is an application-layer protocol.  It defines how a device is
   identified and addressed, how it announces what it can do, and how
   frames carrying data, commands, state and streams are exchanged.  It
   defines nothing about what those frames mean.

   This separation is the protocol's central design decision.  A
   manufacturer publishes a *spec list*: a machine-readable description
   of its product's capability identifiers, payload formats, units and
   human labels.  A consumer imports that description if it wishes to
   interpret the data.  OGDP itself never parses a payload, and a
   receiver that has no spec list can still address, transport and log
   the bytes.

1.2. Design Principles

   Five principles govern every decision in this document.

   P1. Semantics are out of scope.  A sender or receiver MUST NOT need
   to know what a capability means in order to transport its data.

   P2. Simplicity is a requirement.  A fixed header, integer addresses,
   thirteen message types, no protocol or capability negotiation, and no
   handshake a device must implement.  Address assignment is a defined
   configuration exchange, not negotiation.  An 8-bit microcontroller is
   expected to parse a frame with a structure overlay.

   P3. The network is untrusted and unreliable.  Frames may be lost,
   duplicated, reordered or forged.  Reliability is bounded and
   optional; authentication belongs to the transport binding.

   P4. No runtime registry dependency.  A device's configured address is
   its default and needs no server, registry or broker to be reached.  It
   may be temporarily reassigned by a peer (Section 3.5), but nothing is
   looked up at runtime and no service must be present.

   P5. Meaning is published, not negotiated.  There is no version
   negotiation for payloads and no capability discovery beyond a list of
   identifiers.

1.3. Synopsis

   A device has a 48-bit address: a 16-bit manufacturer number, a 16-bit
   product type, and a 16-bit unit serial.  It broadcasts an
   Introduction frame and a Capability Announcement when it starts.  An
   engine that hears the announcement learns which capability
   identifiers the device supports; it learns what they mean only from
   the manufacturer's spec list.

   To read a value, an engine sends a Request naming a capability and a
   correlation identifier; the device answers with a Response.  To
   receive a continuous value, either side opens a Stream; data then
   arrives as Data frames until the stream is closed.  A device that has
   been offline may deliver a backlog as a Transfer, which is atomic:
   records become visible only when the whole set has arrived and its
   checksum matches.

   A command may be addressed to one device, to every device of a
   product type, or to every device from a manufacturer.  The last two
   are how one frame configures a fleet.  Acknowledgements confirm that
   a frame arrived and parsed, and nothing more.

   There is no connection, no session and no runtime registration: a
   device is reached at its configured address, which a peer may
   temporarily reassign for one boot.  The registry is a publication of
   what addresses mean, consulted by consumers, never by a device at
   runtime.  A frame is self-delimiting; a binding decides how frames map
   onto its own units.  Security is a property of that binding.

1.4. Requirements Language

   The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT",
   "SHOULD", "SHOULD NOT", "RECOMMENDED", "NOT RECOMMENDED", "MAY", and
   "OPTIONAL" in this document are to be interpreted as described in
   BCP 14 [RFC2119] [RFC8174] when, and only when, they appear in all
   capitals, as shown here.

1.5. Terminology

   Device:    A participant that announces capabilities and exchanges
              frames.  A device has an address and at least one
              capability.

   Engine:    A participant that addresses devices: a controller,
              referee system, game engine, farm system or similar.  An
              engine is itself a device with its own address.

   Capability: One numbered way of interacting with a device: a value it
              reports, a command it accepts, or a stream it emits.

   Spec list: The manufacturer's published description of what its
              capabilities mean.  Not part of the wire format.

   Address:   A 48-bit value of manufacturer, type and device numbers
              (Section 3).

   Fully qualified address:
              An address whose manufacturer, type and device fields are
              all non-zero: it names one individual device.

   Partially qualified address:
              An address with at least one zero field, used to reach a set
              of devices.  The all-zero address is the broadcast form.

   Frame:     One OGDP message: a header, an optional timestamp, and a
              payload.

   Binding:   A mapping of OGDP frames onto a transport's units, with a
              statement of what that transport guarantees.

2. Protocol Model

2.1. Roles

   OGDP defines two roles and no hierarchy.  A device serves
   capabilities; an engine consumes or commands them.  The distinction
   is behavioural, not structural: a frame is addressed to a device, and
   the sender may be either role.  A device MAY command another device.

   Nothing in the protocol requires an engine to be present, to
   register, or to acknowledge anything.  A device announces into
   whatever medium it is attached to and operates whether or not anyone
   is listening.

2.2. Addressing Model

   Every participant has a 48-bit address.  Addresses are hierarchical:
   manufacturer, then product type, then unit.  A zero in a trailing
   field means "any", which is what makes group addressing possible
   without flags, lookup tables or aliases.

   Addressing needs no service at runtime.  There is no join, no lease and
   no registration with a server, and no conflict resolution.  A device's
   configured address is its default; a peer may temporarily reassign the
   manufacturer and type for one boot (Section 3.5), and the device number
   is never reassigned.  Two devices can still share an address if a
   manufacturer reuses a type and serial, or if a peer assigns the same
   temporary address to two devices, and the protocol cannot detect
   either.

2.3. Capabilities and Meaning

   A capability is a 16-bit identifier and, on the wire, nothing else.
   What a capability does is defined in two places only:

   *  The manufacturer's spec list, which a consumer imports; and

   *  The message type used, which says whether the frame is data, a
      request, a response, a stream operation or a transfer.

   Payload bytes are opaque to OGDP.  The protocol MUST NOT inspect a
   payload to route, validate or authorise a frame.

3. Identifiers

3.1. Address Format

   An address is 48 bits, transmitted most significant octet first:

      0                   1                   2                   3
      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1
     +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
     |        Manufacturer (16)      |            Type (16)          |
     +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
     |                          Device (16)                          |
     +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

                    Figure 1: 48-bit Address Layout

   Manufacturer
       16 bits, allocated by the OGDP registry.  0x0000 is the wildcard
       and is never a device's value; 0xFF00 to 0xFFFE are permanently
       reserved for unregistered devices; 0xFFFF is reserved.

   Type
       16 bits, assigned by the manufacturer to a product.  0x0000 is the
       wildcard.

   Device
       16 bits, assigned by the manufacturer to a unit within a type.
       0x0000 is the wildcard.

   A device never uses 0x0000 in any field: its manufacturer, type and
   device number are all non-zero.  0x0000 means "any" in a destination
   and never identifies anything.

   The registry key for a product is the pair (manufacturer, type), 32
   bits, and is permanent.

   Allocation is administrative, not operational.  A manufacturer
   number is assigned by the registry so that addresses stay unique, but
   nothing in the protocol consults the registry at runtime.  A device
   knows its own address from firmware; an engine uses numbers it has
   been given.  Two participants communicate with no registry access, no
   lookup and no network beyond the binding between them.

   Unregistered devices.  A device with no registry allocation MUST use a
   manufacturer in 0xFF00 to 0xFFFE.  Those 255 values are reserved
   permanently: they are never allocated to a manufacturer, so an
   unregistered address can never later collide with a registered one,
   and a device that starts in this range stays there.  An unregistered
   device also:

   *  chooses its type from 0x0001 to 0xFFFF;

   *  chooses its device number at random from 0x0001 to 0xFFFF, not
      sequentially, so that two units of the same prototype do not both
      start at 0x0001;

   *  is used for development, evaluation or a pilot only, never sold
      with an unregistered address; and

   *  accepts that a collision with another unregistered device is
      resolved by the operator changing one address.

   A device with a registered manufacturer MAY use any type from 0x0001 to
   0xFFFF, because the manufacturer prefix makes it unique across makers.

3.2. Address Matching

   A zero field in a destination is a wildcard, so one address can reach
   one device, a product, a manufacturer, a product across manufacturers,
   or everything.  An address with no zero field is a fully qualified
   address and names one device; any address with a zero field is a
   partially qualified address and names a set.  A frame addressed to A is
   accepted by a device whose own address is D when every field of the
   destination is zero or equal to the device's:

      (A.M == 0 or A.M == D.M) and
      (A.T == 0 or A.T == D.T) and
      (A.D == 0 or A.D == D.D)

   Because a device never has a zero field, the all-zero destination
   reaches every device and no device can be confused with a wildcard.

   Two destination shapes are invalid, because they would match by
   coincidence rather than intent: a type wildcard requires a device
   wildcard (T = 0 implies D = 0), and a manufacturer wildcard requires a
   device wildcard (M = 0 implies D = 0).  The type-only form
   0000 TTTT 0000 is deliberate: it reaches a product even after its
   manufacturer number changes, which is what a maker buy-out looks like.
   Targeting by type alone is a wider reach than manufacturer and type
   together, and choosing between them is the sender's call.  A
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
      | Manufacturer   | 0x0000             | Wildcard; not a device |
      | Manufacturer   | 0xFF00 - 0xFFFE    | Unregistered devices   |
      | Manufacturer   | 0xFFFF             | Reserved               |
      | Type           | 0x0000             | Any type (D must be 0) |
      | Device         | 0x0000             | Any device             |
      | Capability     | 0x0000             | Re-announce            |
      | Message type   | 0x0                | Invalid                |
      | Message type   | 0xF                | Extended               |
      | Source field   | all zeros (flag)   | Not asserted           |
      | Flag bits      | 4 - 7              | Reserved               |
      +----------------+--------------------+------------------------+

              Table 2: Reserved Values

3.4. Capability Identifiers

   Capability identifiers are 16 bits.  IDs 0x0000 to 0x000F are reserved
   for this protocol (Sections 7.3 and 5.16); 0x0010 to 0xFFFF are defined
   by the spec list for a (manufacturer, type).

   There is no protocol-level scoping of a capability by the form of
   address: any capability may be used with any addressing.  That is
   deliberate.  A command addressed to MMMM 0000 0000 reaches every
   device that maker sells, and each device interprets the capability
   according to its own type's spec list.  A device that does not
   implement the capability ignores the frame silently, exactly as it
   ignores any other group-addressed command it cannot apply.  An
   individually addressed request naming an unknown capability is
   answered 0x03.

3.5. Controller-Assigned Addresses

   A device is not limited to the manufacturer and type in its firmware:
   a controller may assign temporary values for the duration of one boot.
   The device number never changes.

   *  The device uses its configured manufacturer and type until a
      controller assigns others.

   *  A peer assigns by sending a fully qualified request to capability
      0x0001 (Section 5.16), naming a manufacturer, a type, or both.
      "Controller" is the deployment role that usually does this, not an
      authority the protocol grants.

   *  Every value assigned MUST come from the unregistered range:
      manufacturer 0xFF00 to 0xFFFE, type 0x0001 to 0xFFFF.  A request
      that would leave the device outside that range is refused with
      error 0x04 and nothing changes, including a request that omits the
      manufacturer while the device's current manufacturer is registered,
      since the result would be a registered address.

   *  Any device supports this, whether its configured manufacturer is
      registered or already in the unregistered range.  Inside that range
      an assigned device is indistinguishable from one that was never
      registered; the controller's mapping is the only record of which is
      which.

   *  The assignment takes effect for every frame after the response.
      The device uses the assigned manufacturer and type in its source
      address, and other participants MUST use the assigned values when
      addressing it in the destination field.

   *  An assigned address is volatile.  It remains effective until the
      device next enters the Boot state (Section 6), until capability
      0x0002 releases it, or until another assignment replaces it.
      Entering Boot restores the configured manufacturer and type.

   *  Assignment changes addressing only.  It does not alter the device's
      underlying manufacturer, product or capabilities, and it does not
      reset its boot_id or its sequence.

   *  A partially qualified request naming 0x0001 or 0x0002 is ignored,
      like every other group-addressed request: one assignment must name
      one device.

   *  After the new values take effect the device SHOULD send an
      Introduction and then an Announcement from the new address, keeping
      the same boot_id, so that peers can learn its capabilities.  A peer
      treats the new address as a new peer identity: its duplicate window
      and correlation table start empty, while the device's sequence
      continues.

   *  OGDP neither authenticates nor authorises assignment.  A deployment
      that needs that uses a binding or a manufacturer mechanism (Section
      14).

   *  Two devices may be assigned the same address; the protocol cannot
      detect it, and avoiding it is the controller's responsibility.

4. Frame Format

4.1. Header Layout

   Every frame begins with a 17-octet header.  The header has no
   optional fields, so every field has a constant offset and a structure
   overlay is exact.

      +--------+--------+--------------------------------------------+
      | Offset | Length | Field                                      |
      +--------+--------+--------------------------------------------+
      | 0      | 1      | Version (4 bits) | Message type (4 bits)    |
      | 1      | 1      | Flags                                      |
      | 2      | 1      | Sequence                                   |
      | 3      | 6      | Destination address                        |
      | 9      | 6      | Source address                             |
      | 15     | 2      | Payload length                             |
      | 17     | 6      | Timestamp (present only when TIMESTAMP)    |
      | 17/23  | n      | Payload                                    |
      +--------+--------+--------------------------------------------+

              Table 3: Frame Layout

   The header is 17 octets.  With the timestamp it is 23, and the
   payload begins at that same offset.  The first octet is drawn in
   Figure 2; bits are numbered from the least significant bit.

      0 1 2 3 4 5 6 7
     +-+-+-+-+-+-+-+-+
     | Version | Type  |
     +-+-+-+-+-+-+-+-+

              Figure 2: First Octet

4.2. Version and Message Type

   The version occupies bits 7 to 4 of the first octet and is 1 for this
   document.  A receiver that sees any other version discards the frame
   and MAY report error 0x02.

   The message type occupies bits 3 to 0:

      0x0        Invalid; discard
      0x1-0xE    Defined in Section 5
      0xF        Extended; the first payload octet is the type

   Extended type values are allocated by this specification when the
   direct types are exhausted.  They are never allocated by vendors.  A
   receiver that does not recognise an extended type discards the frame.
   The extended type value 0x00 is invalid.

   Allocation by the specification is deliberate: a manufacturer that
   needs a new operation defines a capability, not a message type.
   Message types are the protocol's verbs; capabilities are the device's
   nouns.

   Versioning.  The version field exists so that an incompatible change
   is recognised rather than misparsed.  Compatible additions -- a new
   capability, a new use of a capability range, a new extended message
   type -- never change it.  There is no version negotiation: a sender
   emits one version and a receiver either understands it or discards it.
   A future incompatible version is a different protocol name on the
   binding, not a higher number in this field carrying different
   semantics.

4.3. Flags

      +-----+------+------------------+-----------------------------+
      | Bit | Mask | Name             | Meaning                     |
      +-----+------+------------------+-----------------------------+
      | 0   | 0x01 | ACK_REQ          | Wants a 0x7 acknowledgement |
      | 1   | 0x02 | SOURCE_OMITTED   | Source field is zeros       |
      | 2   | 0x04 | HISTORICAL       | Recorded, not live data     |
      | 3   | 0x08 | TIMESTAMP        | A timestamp follows         |
      | 4-7 |      | Reserved         | Zero on send; ignored       |
      +-----+------+------------------+-----------------------------+

              Table 4: Flags

   A sender MUST NOT set a reserved bit.  A receiver MUST ignore one.

4.4. Addresses

   The destination and source fields are each a 48-bit address as
   defined in Section 3.1.

   The source field is present in every frame.  When SOURCE_OMITTED is
   set, the sender MUST transmit six zero octets in it, and the receiver
   MUST NOT interpret the field as an address: the peer is whatever the
   binding says it is.  When the flag is clear, the source MUST NOT be
   all zeros.

   A binding that cannot authenticate its peer MUST discard frames that
   set SOURCE_OMITTED (Section 14).

   A relay, proxy, gateway or any component that carries more than one
   device over a single association MUST NOT set SOURCE_OMITTED: the
   source field is the only identity that survives multiplexing, and
   omitting it makes two devices indistinguishable to the receiver.
   Omitting the source is safe only where the binding provides a
   one-to-one association.

4.5. Length

   The length is a 16-bit unsigned integer in network byte order.  It
   counts payload octets only: it excludes the header and the timestamp.
   A receiver reads 17 octets of header, then length octets of payload,
   and the frame is complete.

   The length field allows a payload of up to 65,535 octets.  The largest
   legal frame is therefore 65,558 octets: 17 header, 6 timestamp, 65,535
   payload.

4.6. Timestamp

   When the TIMESTAMP flag is set, six octets follow the length field
   and precede the payload.  The value is a 48-bit unsigned integer.

   OGDP assigns it no epoch, no unit and no meaning.  The spec list for
   the device's type MUST define both, and a device MUST NOT set the flag
   unless its type's entry does.  OGDP makes no guarantee about clock
   accuracy, synchronisation, monotonicity, or comparability between
   devices.  A receiver MUST treat the value as the device's own
   statement, never as an ordering authority.  A device without a clock
   omits the flag and the receiving engine records arrival time instead.

4.7. Byte and Bit Order

   All multi-octet integers are big-endian: the most significant octet
   is transmitted first.  This applies to addresses, lengths,
   timestamps, identifiers, and the CRC32 of a transfer.

   Bits are numbered from the least significant bit of each octet, so
   flag bit 0 corresponds to mask 0x01.

4.8. Maximum Size and Truncation

   A frame that ends before the number of octets declared by its length
   is truncated.  A receiver MUST discard it silently: a partial frame
   is exactly the case in which the source and correlation may be the
   corrupted fields, so there is nothing trustworthy to answer.

   A frame that is complete but internally inconsistent -- a length
   shorter than the fields its message type requires, a transfer phase
   outside its range -- is malformed.  A receiver
   answers error 0x01 when the frame is a Request, Stream Open or
   Transfer whose correlation survived, and discards it otherwise.

   A receiver MUST NOT allocate a buffer from an untrusted length.  It
   knows its binding's maximum frame size (Section 11) and rejects,
   without allocating, any frame whose header plus payload would exceed
   it.

5. Message Types

   Every type below states its payload layout, which fields are
   mandatory, and what answer, if any, it expects.  All multi-octet
   payload fields are big-endian.

5.1. Introduction (0x1)

   Sent by a device, normally to the broadcast address, before any other
   frame after a boot.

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

   There is no clock field.  A timestamp in the frame is meaningful only
   if the device's spec list defines it (Section 4.6), and OGDP never
   interprets it.

5.2. Capability Announcement (0x2)

   Sent by a device.  The payload is a 16-bit count followed by that
   many 16-bit capability identifiers.

   A receiver MUST deduplicate identifiers.  An identifier of 0x0000 in
   the list MUST be ignored, because it is implicit.  A receiver MUST
   retain identifiers it does not recognise: interpretation requires the
   spec list, not recognition.

   The payload length MUST equal 2 + 2 x count.  Any other value is a
   malformed frame and is discarded silently, because an Announcement
   carries no correlation to answer with (Section 12.2).  A count of zero
   is valid and means the device currently exposes no capabilities.

5.3. Capability Update (0x3)

   As 0x2.  The list replaces the previous list entirely.  A capability
   absent from the new list is removed; any stream open on it is closed
   by both sides; an outstanding Request naming it is answered with error
   0x08 Not available (or abandoned by the requester); a Response or Data
   frame naming it is discarded; and an engine discards values it held
   for it.  The device itself is not reset and its other capabilities
   continue.

5.4. Data (0x4)

   Sent by either role.  The payload begins with a 16-bit capability
   identifier followed by opaque octets.

   A Data frame for a capability whose stream is open at the receiver is
   stream data; otherwise it is an event.  This is decided by the
   receiver's stream table, not by the frame, which is why Data carries
   no stream identifier.

   Data is never answered.  A Data frame naming an unknown capability is
   ignored.

5.5. Request (0x5)

   Sent by either role.  The payload is a 16-bit capability identifier,
   a 16-bit correlation identifier, then opaque octets.

   A Request MUST be answered with a Response or an Error, unless it was
   group-addressed (Section 5.15).

5.6. Response (0x6)

   Sent by either role.  The payload is the 16-bit correlation
   identifier copied from the Request, then opaque octets.

   A Response for which no request is outstanding MUST be discarded
   silently.

5.7. Acknowledgement (0x7)

   Sent by either role.  The payload is the one-octet sequence number
   being acknowledged.

   An acknowledgement confirms that a frame arrived and that its header
   parsed.  It says nothing about the payload, and nothing about whether
   a request was accepted; that is what Response and Error are for.

5.8. Error (0x8)

   Sent by either role.  The payload is the correlation identifier of
   the failed request and a one-octet code (Section 12).

   An Error MUST NOT be answered with another Error.

5.9. Keep-Alive (0x9)

   Sent by either role.  Empty payload.  It indicates that the sender is
   still present.

   The message type exists because a shared medium has no connection
   state to observe: on a radio or a datagram binding, silence is the
   only signal that a device has gone, and there is no link layer to
   report it.  On a connection-oriented binding it is unnecessary and a
   receiver MAY ignore it.  The interval is the binding's, not the
   protocol's.

5.10. Unavailable (0xA)

   Sent by a device to the broadcast address as a deliberate departure.
   The payload is a one-octet reason whose values are defined by the
   implementation.

5.11. Stream Open (0xB)

   Sent by either role.  The payload is a 16-bit capability identifier,
   a 16-bit correlation identifier and a 16-bit requested rate in hertz.

   The receiver answers with a Response carrying the rate it will
   actually deliver, or with an Error.  A rate of 0 requests "as fast as
   the capability declares".

5.12. Stream Close (0xC)

   Sent by either role.  The payload is a 16-bit capability identifier
   and a one-octet reason.  A close for a capability that is not
   streaming is ignored.

5.13. Transfer (0xD)

   Sent by either role.  The payload begins with a 16-bit transfer
   identifier and a one-octet phase, followed by the body for that phase
   (Section 9).

5.14. Extended Types (0xF)

   The first payload octet is the message type.  Allocation is by this
   specification; see Section 4.2.

5.15. Reply Expectations

      +------------+--------------------------------------------------+
      | Type       | Answer                                           |
      +------------+--------------------------------------------------+
      | 0x5        | Response or Error, unless group-addressed        |
      | 0xB        | Response (accepted rate) or Error                |
      | 0xD        | None; a failure is reported with Error           |
      | all others | None                                             |
      +------------+--------------------------------------------------+

              Table 6: Reply Expectations

   Group-addressed requests.  A Request addressed to the broadcast
   address, a manufacturer or a type is answered by no device, because one
   reply per device would be a storm.  The single exception is capability
   0x0000: its announcement is sent unicast to the requester, or over the
   binding that identifies the requester when SOURCE_OMITTED is set.
   Responses to a group request are never sent to the group.

   Acknowledgements on group frames.  ACK_REQ MUST NOT be set on a
   group-addressed frame.  A receiver that sees it MUST ignore it.

   Unicast-only capabilities.  A capability MAY be declared
   unicast-only in the spec list.  A device MUST then ignore a
   group-addressed Request naming it, silently, for the same reason that
   all group requests are silent.  An individually addressed Request is
   answered normally.

5.16. Protocol Capabilities

   IDs 0x0000 to 0x000F are reserved for this protocol and MUST NOT be
   defined by a manufacturer.  Three are implicit on every device:
   0x0000, 0x0001 and 0x0002.  A device need not list them in an
   announcement, and a receiver MUST treat them as implemented whether or
   not they appear; listing them is harmless.  The rest are reserved for
   future use.

   Assign address (0x0001)
      The request payload is one flags octet followed by a 16-bit value
      for each bit set.  Bit 0 means a manufacturer follows, bit 1 a type
      follows; bits 2 to 7 are reserved and MUST be zero.  The payload is
      therefore exactly 3 octets when one bit is set and 5 when both are;
      any other length, or any reserved bit set, is answered with error
      0x04.  Each value MUST be non-zero and from the unregistered range
      of Section 3.5.  A successful assignment is answered with an empty
      Response sent to the old address; the new values apply to every
      frame after that response.

   Release address (0x0002)
      Empty request payload.  The device returns to its configured
      manufacturer and type and answers with an empty Response sent to
      its current address.

   Any peer may send these; "controller" describes the deployment role
   that usually does, not an authority the protocol grants.  Both MUST be
   addressed to a fully qualified address; a group-addressed request is
   ignored like any other.  A device MUST implement both.

6. Device Lifecycle

   A device passes through five states.  None of them requires an
   acknowledgement, a registration, or an engine to be present.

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

   Reconnection.  A device that reconnects to a binding sends 0x1 and
   then 0x2, or 0x3 if its capabilities changed while it was away.  An
   engine retains the capability list across a disconnect: a lost link
   is not a capability change.  It closes streams and marks values
   stale, but does not forget the device until the binding or the
   operator says so.

   Reboot.  A different boot_id means the device rebooted.  The engine
   MUST reset its sequence and duplicate state for that source and
   expect a fresh announcement.

   Repetition.  An Introduction or Announcement may arrive more than
   once, after a reboot or on request.  Receivers MUST treat a repeat as
   idempotent.

   A missed announcement.  On a lossy medium a receiver may see Data or
   Requests from a device whose announcement never arrived.  The absence
   of a capability list is not an empty list: the receiver MUST NOT
   interpret Data, and MUST answer a Request naming a capability it has
   no list for with 0x03.  It SHOULD request an announcement through
   capability 0x0000, and until one arrives it may log the Data as
   uninterpreted while treating the peer as addressable but opaque.

7. Capabilities

7.1. Capability Identifiers

   A capability identifier is 16 bits.  Its meaning is defined by the
   spec list for a (manufacturer, type); the protocol applies no scoping
   to it and no range constrains it.  There is no protocol-level scoping
   of a capability by the form of address: any capability may be used
   with any addressing.

   That is deliberate.  A command addressed to MMMM 0000 0000 reaches
   every device that maker sells, and each device interprets the
   capability according to its own type's spec list.  A device that does
   not implement the capability ignores the frame silently, exactly as it
   ignores any other group-addressed command it cannot apply.

7.2. Announcement Processing

   On receiving 0x2 or 0x3, a receiver replaces the stored list with the
   announced one, after deduplication and after discarding any 0x0000.
   Identifiers absent from the new list are removed.  Identifiers the
   receiver does not recognise are retained and remain addressable.

   If two announcements are processed concurrently, the later one wins.

7.3. Capability Zero

   Capability 0x0000 is reserved on every device and is one of the
   capabilities every device must implement (the others are 0x0001 and
   0x0002, Section 5.16).

   *  A Request naming it re-announces the capability list; the payload
      is ignored.

   *  It may be group-addressed, so one broadcast discovers a network.

   *  It is implicit: it need not appear in an announcement, and a
      receiver MUST treat it as present.  Section 5.16 lists the other two
      implicit capabilities, 0x0001 and 0x0002.

   *  A Data frame naming it is ignored.

7.4. Capability Semantics

   Nothing about meaning is on the wire: no name, no unit, no scale, no
   range, no enumeration label, no default, no direction, no payload
   format.  A capability is an identifier and a sequence of octets.
   Whether those octets are a temperature, a position or a signature is
   defined by the spec list (Section 13).

8. Streams

   A stream is a continuous flow of 0x4 frames for one capability.  It
   exists only between a Stream Open and a Stream Close.

   One stream per capability.  The capability identifier is the stream's
   identity.  Two concurrent streams of one capability are not
   expressible.

   Opening.  0xB carries the capability, a correlation and the requested
   rate.  The receiver answers with a Response carrying the rate it will
   deliver, or an Error.  It MAY accept a lower rate than requested; it
   MUST NOT accept a higher rate than the capability declares.

   Rate.  A rate is a request, not a schedule.  A sender MAY deliver
   slower than it promised.  A rate of 0 means "as fast as the
   capability declares".

   Reopening.  0xB for a capability that is already streaming
   renegotiates the rate.  It is answered like a first open and does not
   interrupt the stream beyond frames already in flight.

   Closing.  Either side may send 0xC at any time.  A close for a
   capability that is not streaming is ignored.  Simultaneous closes are
   harmless: the second is a no-op.

   Failure.  A device that can no longer serve a stream sends 0xC with
   reason 0x02.  An engine that receives nothing for three expected
   intervals treats the stream as closed.  Either side may reopen.

   Data before the answer.  A 0x4 for a capability is stream data only
   while the receiver has that stream open.  Before the Response and
   after a Close, it is an event.

   Reliability.  Stream data is best effort.  Frames may be lost and are
   not retransmitted; sequence numbers reveal gaps; ordering is the
   binding's.  There is no credit or flow control beyond the binding's.
   A value that must arrive reliably is read with a Request, or
   delivered in bulk with a Transfer.

9. Historical Data and Transfers

9.1. Historical Data Frames

   A single recorded value is a 0x4 frame with the HISTORICAL flag set
   and, normally, a timestamp.  Such a frame MUST NOT update live
   presence and MUST NOT fire a live rule.  It is appended to a log with
   its own time; a replay may evaluate it later.

9.2. Transfer Phases

   A backlog is delivered as a Transfer.  The payload begins with a
   16-bit transfer_id and a one-octet phase:

      +-------+-----------------------------------------------+
      | Phase | Body after transfer_id and phase              |
      +-------+-----------------------------------------------+
      | 0     | capability_id (16), count (32)                 |
      | 1     | index (32), then octets                        |
      | 2     | count (32), crc32 (32)                         |
      | 3     | reason (8)                                     |
      +-------+-----------------------------------------------+

              Table 7: Transfer Phases

   index is a byte offset into the transfer's data, counting from zero
   at the first octet of the first data chunk.  count is the total
   number of data octets, not a number of records.  The octets are an
   opaque stream; records live inside it and are defined by the spec
   list.

   transfer_id is chosen by the sender and is unique among that sender's
   in-flight transfers.  It MUST NOT be reused while its transfer is
   active.  After completion, abort or timeout it MAY be reused; a
   receiver that has forgotten the transfer treats the identifier as
   new.

   Size and concurrency.  The protocol maximum is 16 MiB per transfer.  A
   receiver MUST refuse a Begin whose count exceeds its limit with error
   0x0C, and MUST NOT allocate count octets up front: data is buffered as
   it arrives, and the only guaranteed allocation is one maximum-size
   frame.  At most one transfer may be in flight per sender and
   capability; a second Begin while one is active is refused with error
   0x06 Busy.  A receiver MUST also bound the total memory it commits to
   transfers across all peers and capabilities, and refuse a Begin with
   0x0C when that bound would be exceeded.  32 MiB is a sensible default;
   an implementation that chooses another value MUST document it.

9.3. Ordering and Gaps

   Data chunks MUST be sent in increasing index order.  A receiver MAY
   buffer a chunk that arrives early, but MUST fail the transfer if a
   gap remains at the end, or if a chunk conflicts with octets already
   accepted at the same offset.  A chunk that duplicates octets already
   received, octet for octet, is ignored.  A chunk that overlaps accepted
   octets with identical content is accepted and only the new octets are
   kept; an overlap whose content differs fails the transfer, because the
   sender has sent two versions of the same octet.

9.4. Completion

   A transfer is complete only when the End phase arrives with a count
   equal to the octets received and a matching crc32.  Until then the
   receiver holds the data and delivers nothing.  On completion the
   records become available in one operation: a partial backlog MUST NOT
   appear as a partial history.

9.5. Checksum

   The crc32 is CRC-32/ISO-HDLC as used by [RFC1952]: polynomial
   0x04C11DB7 in reflected form 0xEDB88320, initial value 0xFFFFFFFF,
   input and output reflected, final XOR 0xFFFFFFFF.  The result is
   transmitted big-endian.

9.6. Restart

   A receiver that detects a gap, a count mismatch or a checksum mismatch
   sends an Error with the transfer_id as its correlation and code 0x0A.
   The sender then restarts from offset zero with a new transfer_id.  An
   interrupted transfer does not resume, because resuming would require
   per-chunk state that this protocol does not carry.

   Either side may send phase 3 (Abort), after which the receiver
   discards everything held.

   Records delivered by a transfer are historical by definition: they
   MUST NOT update live presence and MUST NOT fire a live rule, whether
   or not the frames carried the HISTORICAL flag.

   Timeouts and cleanup.  A transfer with no Data for 30 seconds is
   abandoned by the receiver, which discards everything held and MAY
   send an Error with the transfer_id as correlation and code 0x0A.  The
   sender may then restart.  The buffer is freed on completion, on abort
   and on timeout, and a transfer abandoned for a further 30 seconds is
   forgotten entirely.

   The CRC is not security.  It detects accidental corruption and
   truncation.  It is not a signature, it does not authenticate the
   sender, and anyone who can inject frames can recompute it.
   Authentication and integrity against an adversary are the binding's
   business (Section 14).

10. Reliability

10.1. Sequence Numbers

   The sequence is eight bits, per peer, and increments by one per
   frame sent.  It starts at zero on each boot and wraps from 255 to
   zero.  A reconnection within the same boot continues the count; a
   reboot starts again at zero, and boot_id makes that distinguishable.

   A receiver keeps a window of 32 sequence values per peer and
   discards a repeat inside it.  At 50 frames per second a wrap occurs
   every five seconds, and at 200 per second every 1.3 seconds, which is
   why the sequence is a filter and not a guarantee.

   Peer identity.  A peer is identified by its source address, except
   where SOURCE_OMITTED is used: there the binding association is the
   identity -- the connection, link or characteristic handle -- and it
   must be stable for the lifetime of that association.  Duplicate windows
   and correlation tables are keyed by that association identity, so two
   associations are two peers even when both omit the source.  A binding
   that cannot supply a stable association identity MUST NOT permit
   SOURCE_OMITTED.

   Boot identity.  boot_id travels only in the Introduction.  A receiver
   stores the most recent boot_id per peer and applies it to every later
   frame from that peer.  A peer whose first frames arrive before its
   Introduction is accepted under the existing window with the boot id
   unknown; the first Introduction then adopts that id without resetting
   the window.  A later Introduction with a different id resets the
   window.  If the Introduction after a reboot is lost, the first frames
   of the new boot may be discarded as too old until a resynchronising
   frame is accepted; the window recovers then, and the stale boot id is
   replaced at the next Introduction.

10.2. Acknowledgements

   An acknowledgement (0x7) confirms receipt and header parsing only.
   It carries the acknowledged sequence and no other state.

   A sender SHOULD NOT request an acknowledgement on a binding that
   already delivers reliably, such as TCP, WebSocket or BLE indications.
   It exists for datagrams and radio.

   A receiver MUST answer ACK_REQ unless the binding's flow control
   prevents it, in which case the sender treats the frame as lost.

   An acknowledgement names exactly one sequence.  At most 32 frames are
   in flight, so no two share a sequence: the sender matches the
   acknowledgement to the single outstanding frame with that value and
   ignores one that matches none.  An acknowledgement never covers more
   than one frame, and a wrapped sequence cannot be confused while the
   window is smaller than 256.

10.3. Duplicate Detection

   A receiver keeps one window per peer.  State is two values: hi, the
   sequence one past the highest accepted, and seen, a 32-bit map in
   which bit i means (hi - 1 - i) mod 256 was accepted.  On a frame with
   sequence S and boot B:

      if no state for this source, or B != stored boot_id:
          boot_id = B; hi = (S + 1) mod 256; seen = 1; accept

      d = (S - hi) mod 256
      if d == 0:                      # the expected frame
          accept; hi = (hi + 1) mod 256;
          seen = ((seen << 1) | 1) & 0xFFFFFFFF
      elif d < 32:                    # ahead by 1..31: accept and jump
          # shift in a 64-bit intermediate: at d = 31 the result is 1
          accept; seen = (((uint64)seen << (d + 1)) | 1) & 0xFFFFFFFF;
          hi = (S + 1) mod 256
      elif d >= 224:                  # behind by 1..32
          back = 256 - d
          if seen & (1 << (back - 1)): duplicate
          else: accept as late; seen |= 1 << (back - 1)
      elif d < 128:                   # ahead by 32..127: resynchronise
          accept; hi = (S + 1) mod 256; seen = 1
      else:                           # behind by 33..128
          discard silently

   A duplicate MUST be discarded without executing anything: a repeated
   command MUST NOT be applied twice.  If it carried ACK_REQ and the
   original was acknowledged, the receiver SHOULD acknowledge the
   duplicate again, because a lost acknowledgement is the usual reason a
   duplicate exists.

   A frame behind by more than the window is discarded silently: it is
   too old to be useful and may be a replay.  A frame ahead by 32 or more
   is accepted and the window resynchronises, because the alternative is
   to lose a source for the rest of its boot.

   The window is reset by an Introduction carrying a different boot_id.
   If that Introduction is missed on a lossy medium, the first frames
   after a reboot may be misclassified; this is accepted, because the
   sequence is a filter and not a guarantee.

10.4. Retransmission

   A retransmission is the same frame again: same sequence, same
   correlation, same payload, and the same timestamp when one is
   present.

   At most one retransmission is permitted, after a binding-defined
   timeout of approximately twice the expected round trip -- about 200 ms
   on a wired or Wi-Fi link and a second or more on radio.  On
   exhaustion the sender treats the frame as unacknowledged and informs
   its own application.  It MUST NOT continue retrying.

10.5. Correlation

   A Request carries a requester-chosen 16-bit correlation, unique among
   that requester's in-flight requests to that destination.  The same
   value MAY be used towards a different peer.  A Response or Error is
   matched to the outstanding request by the pair (peer identity,
   correlation), which is why a Response needs no capability identifier:
   the request it answers is already known from the pair.

   Simultaneous requests are independent; a requester may have up to
   65,535 outstanding to one peer, each with its own correlation.
   Responses may arrive in any order and are matched by correlation.

   A requester MUST NOT reuse a value while its request is outstanding.
   Timeout is the requester's choice, not a protocol timer: on timeout it
   discards the entry and MAY reuse the value.  A Response or Error that
   arrives for no outstanding request MUST be discarded silently and MUST
   NOT be answered with an Error.

   Reboot or lost connectivity clears the table.  A requester MUST
   discard every outstanding entry when a source's boot_id changes or the
   binding reports a disconnect, and MAY restart its numbering at zero,
   because the peer keeps no per-request state between frames.

10.6. Ordering

   Ordering is the binding's.  TCP and WebSocket preserve it; a radio
   may not.  A receiver that requires order buffers by sequence.

10.7. Replay

   This protocol does not defend against replay.  The sequence wraps and
   an attacker can choose it.  Replay protection belongs to the binding's
   authentication.  A binding that cannot authenticate its peer is
   unsuitable for commands (Section 14).

11. Transport Bindings

11.1. Binding Requirements

   A binding defines how a frame maps onto its own units, the largest
   frame it can carry, what it already guarantees, and how it handles a
   frame that will not fit.  Every binding MUST state:

   *  the largest frame it can carry;

   *  whether it preserves order;

   *  whether it delivers reliably;

   *  whether it fragments, and how a receiver reassembles; and

   *  what integrity, authentication and confidentiality it provides.

   A frame is self-delimiting: a receiver reads 17 octets of header and
   then length octets of payload.  OGDP has no fragmentation of its own.

   Resource limits.  A receiver MUST know its binding's maximum frame
   size before it reads a length, and MUST reject, without allocating,
   any frame whose header plus payload would exceed it.  A length field
   is untrusted input: allocating on it before the octets arrive is how a
   peer exhausts a peer's memory.  A partial frame that stops advancing
   for the binding's reassembly timeout -- 10 seconds is RECOMMENDED -- is
   discarded and its buffer freed.  An oversized frame is refused with
   error 0x0C when it is a Request, Stream Open or Transfer whose
   correlation survived, and discarded otherwise.

11.2. WebSocket

   The protocol name is carried in the Sec-WebSocket-Protocol header as
   "ogdp.v1".  One binary message carries exactly one frame.  WebSocket
   handles its own fragmentation; OGDP never splits a frame across
   messages, and a receiver does not parse across them.  A declared
   length greater than the message is a truncated frame.  The maximum
   frame is 65,558 unless the implementation declares a lower one.

11.3. TCP

   A byte stream with no message boundaries.  The initiator sends the
   hello -- the four ASCII octets O, G, D, P (0x4F 0x47 0x44 0x50)
   followed by the version octet 0x01 -- immediately after the connection
   is established and before any frame.  A receiver MUST discard bytes
   until it has seen a valid hello, and MUST close the connection if the
   version is not 1.  Frames then follow back to back: the receiver reads
   17 octets of header, then length octets of payload, and repeats.
   Frames may be split or coalesced arbitrarily.  The maximum frame is
   65,558.

11.4. UDP

   One datagram carries exactly one frame, and every datagram begins with
   the five-octet hello, because a datagram binding has no association in
   which to remember it.  A datagram whose first five octets are not a
   valid hello, or whose version is not 1, is discarded.  The hello
   counts toward the datagram: 1,452 octets of IP payload leaves room for
   IPv6 headers on a 1,500-octet MTU, so the maximum frame is 1,447.  A
   datagram longer than the declared frame is malformed and discarded;
   one shorter than the declared length is truncated and discarded
   silently.  Loss, duplication and reordering are expected; a sender
   that cares sets ACK_REQ.  There is no protocol-level fragmentation,
   and IP fragments are not a substitute.

11.5. BLE GATT

   The service UUID is e03396d6-213d-4dd8-a44a-ee7c8a4fcf33; a device
   that advertises puts it in the advertisement, and it is always present
   in the GATT table.  Two characteristics carry the frame byte stream:

      +------------------+----------------------------------------+
      | Characteristic   | UUID                                   |
      +------------------+----------------------------------------+
      | Device to engine | b6f8c9d6-f185-4c4c-a1c5-e866c89bcf42   |
      |                  | Notify; Indicate at the device's option|
      | Engine to device | 7706f3cc-b8dc-4cb1-9b57-3597e24b7cf2   |
      |                  | Write, Write Without Response          |
      +------------------+----------------------------------------+

   A frame may span any number of notifications or writes on its
   characteristic, and the receiver reassembles by the header's length.
   Frames are not interleaved: one frame is completed on a characteristic
   before the next begins on it.  The MTU MUST be negotiated to at least
   185 (182 usable); at the 23-octet default a 17-octet header leaves
   three octets of payload, which is not a usable frame.  Notifications
   give throughput; indications give per-frame confirmation.  The maximum
   frame is 4,096 octets, so a reassembly buffer is bounded regardless of
   what a peer declares.  These three UUIDs are fixed by this
   specification and are never reassigned.

12. Error Handling

12.1. Codes

      +------+---------------------------------+---------------------+
      | Code | Meaning                         | Class               |
      +------+---------------------------------+---------------------+
      | 0x01 | Malformed frame                 | Permanent, frame    |
      | 0x02 | Unsupported protocol version    | Permanent           |
      | 0x03 | Unknown capability              | Permanent           |
      | 0x04 | Bad payload                     | Permanent, payload  |
      | 0x05 | Unauthorised                    | Permanent           |
      | 0x06 | Busy                            | Retryable           |
      | 0x07 | Rate limited                    | Retryable, delayed  |
      | 0x08 | Not available                   | Transient           |
      | 0x09 | Reserved                         |                     |
      | 0x0A | Transfer incomplete or corrupt  | Retryable, restart  |
      | 0x0B | Not implemented                 | Permanent           |
      | 0x0C | Resource limit exceeded         | Permanent, smaller  |
      | 0xFF | Internal                        | Transient           |
      +------+---------------------------------+---------------------+

              Table 8: Error Codes

12.2. When to Send

   An Error may be sent only for a frame that carries a correlation:
   0x5, 0xB or 0xD.  Those are the only types for which the sender is
   waiting.  A malformed Data frame, a stray data frame, or an
   unparseable header is discarded silently, because there is no
   correlation to answer with and a reply would be guesswork.  An Error
   MUST NOT be answered with another Error.

12.3. Retryability

   The class is a hint, not a schedule.  A retryable code may succeed if
   tried again; a permanent one will not, unless the peer's state
   changes.  The protocol defines no backoff; the requester decides, and
   the correlation rules of Section 10.5 are what stop it retrying
   forever.

13. The OGDP Registry

   The registry is a public, git-backed collection of spec list entries:
   one file per organisation, one entry per product type.  It is
   normative for meaning and descriptive for bytes.  It is not an IANA
   registry (Section 15).

13.1. Entry Contents

   Each entry carries the manufacturer number, the type number, a name,
   a status of active or deprecated, a documentation URL, and a
   capability table with the following fields:

      id            the 16-bit capability identifier;
      name          a human label;
      direction     send, receive or both, for authors and diagnostics;
      unicast_only  true where a group request must be ignored;
      format        how to decode the octets;
      unit, scale   what the number is, and its power of ten;
      range         valid bounds;
      enum          value labels;
      max_hz        for streams;
      timestamp     required when the device uses the TIMESTAMP flag:
                    the epoch and resolution of the 48-bit value.

   A capability whose payload carries a signature defines its own key
   material and verification rules in its entry.  This protocol does not
   standardise either, and does not inspect the payload.

   A device MUST NOT set the TIMESTAMP flag unless its type's entry
   declares the epoch and resolution of the value.  The declaration is
   for the consumer; OGDP itself never interprets a timestamp and
   guarantees nothing about a device's clock (Section 4.6).

13.2. Allocation

   Manufacturer numbers are issued by pull request.  0x0000 is the
   wildcard and is never allocated, 0xFF00 to 0xFFFE are reserved for
   unregistered devices, and 0xFFFF is reserved, leaving 65,279
   assignable values.  Type numbers are the manufacturer's own, 0x0001 to
   0xFFFF, never shared between products.  Capability numbers are the
   manufacturer's own, except 0x0000 to 0x000F, which this protocol
   reserves.

   Each product's entry defines its own capability identifiers.  If a
   manufacturer wants the same command to work across its whole fleet, it
   defines the same identifier with the same payload in each of its
   products' entries; the protocol does not enforce that, and a device
   that does not implement an identifier simply ignores a group-addressed
   frame naming it.

   A device operating under a controller-assigned manufacturer and type
   is interpreted through the controller's mapping.  The registry entry
   for the assigned pair may not describe the device, and the protocol
   offers no way to recover the configured pair; that record belongs to
   the controller.

13.3. Deprecation

   Nothing is ever reallocated.  A withdrawn type is marked deprecated
   and remains addressable forever, because a saved rule or a log row
   that names it must never silently point at something else.

13.4. Offline Operation

   A device whose type has no entry still works: it announces its
   capabilities, an engine can address it, and nothing can be
   interpreted until a consumer imports the spec list.  This is the
   intended failure mode.  The protocol does not require the registry to
   function, and an implementation SHOULD be able to operate from a
   cached copy with no network.

14. Security Considerations

14.1. Threat Model

   Four threats matter, and they are different problems.

   Spoofing.  A participant claims to be another.  On a shared medium
   any frame can be forged; on a point-to-point link the binding decides
   who the peer is.

   Injection and replay.  A captured frame is resent, or a fabricated
   one is inserted.  This protocol has no replay defence (Section 10.7)
   and no integrity of its own.

   Eavesdropping.  Frames are readable by anyone on the medium when the
   binding does not encrypt.

   Misuse.  A legitimate peer issues a command it is not permitted to
   issue, or one addressed to a whole class of devices.

14.2. Binding Requirements

   Security is a property of the binding.  This protocol negotiates none
   of it and carries no signature.

      +-------------+------------------------------------------------+
      | Binding     | What it should provide                         |
      +-------------+------------------------------------------------+
      | wss         | TLS with server authentication; client         |
      |             | authentication where devices are addressed     |
      |             | individually                                   |
      | BLE GATT    | LE Secure Connections with bonding; an         |
      |             | unbonded link is unauthenticated               |
      | UDP / radio | a channel layer such as Noise or DTLS, or a    |
      |             | pre-shared key; never bare datagrams           |
      +-------------+------------------------------------------------+

              Table 9: Binding Security Expectations

   Every binding MUST document, for each of integrity, authentication,
   confidentiality and authorisation, whether it provides that property
   and how.  Choosing a binding is the implementer's responsibility: this
   protocol cannot detect that a medium is unauthenticated, cannot tell
   whether a peer is entitled to a capability, and does not attempt to.
   Where a binding cannot provide a property, its limits are the
   implementer's risk to accept, and should be stated plainly in that
   binding's documentation.

14.3. What OGDP Does Not Provide

   There is no signature in the frame, deliberately.  A signature would
   cost 64 octets on every signed frame, a key per unit, and a
   distribution problem the registry would have to solve, and it would
   still not prove that a human acted, that the unit had not been cloned,
   or that the frame was sent only once.

   A manufacturer that needs signed payloads defines a capability for
   it: the signature sits inside the payload, this protocol carries it
   opaquely, and the consumer verifies it against the key published in
   the spec entry.

   Confidentiality is the binding's job.  A frame carried over an
   unencrypted medium is readable by anyone on it.

   OGDP defines no authorisation.  Whether a peer may command a
   capability is the manufacturer's declaration in the spec list and the
   device's implementation; the protocol has no notion of a permission.

   Address assignment is not authenticated by OGDP.  Any peer on the
   binding can issue 0x0001 or 0x0002 unless the implementation or the
   binding prevents it.  A deployment that needs that protection gets it
   from the binding or from a manufacturer mechanism; OGDP neither
   provides nor checks it.

14.4. Group Addressing

   Group-addressed commands raise the stakes rather than lowering them:
   one injected frame can change a whole class of devices.  A deployment
   that carries them SHOULD use an authenticated binding, and the device
   cannot tell whether it has one.  A capability that is unsafe even when
   authenticated -- fire one shot, arm a pyro channel -- is declared
   unicast-only, and the device refuses a group-addressed request naming
   it.

   This is implementation guidance, not a mechanism OGDP implements: the
   protocol has no way to enforce a binding's guarantees.

   Authentication is not permission.  A paired peer is not thereby
   entitled to command every capability.  Permission is per capability,
   declared in the spec list, and enforced by the device.

14.5. Privacy

   A device address is a persistent identifier: it follows the hardware
   and survives resale.  An implementation that records it alongside a
   person's identity creates personal data.  Implementations SHOULD:

   *  scope any identity binding to a session rather than a lifetime;

   *  apply a retention period to raw positional and event logs; and

   *  avoid publishing a unit address together with a person's details.

   Implementations that cannot meet these obligations SHOULD operate
   without identity binding, using addresses only for addressing.

15. IANA Considerations

   This document requests no IANA actions.  Number spaces that might
   otherwise be IANA registries -- manufacturer numbers and message types
   -- are maintained by the OGDP registry described in Section 13, under
   the policy stated there.

   If a future version of this protocol is submitted to the IETF, the
   following would become candidate registries: Manufacturer Numbers
   (16-bit, first-come), Message Types (4-bit and extended 8-bit,
   specification required), and Transfer Phases (8-bit, specification
   required).

16. Conformance

   Conformance is defined per role, and every clause below is intended
   to be testable.

16.1. Device

   A conforming device:

   *  emits and parses the 17-octet header with big-endian fields and the
      bit order of Section 4.7;

   *  accepts frames matching its address by the predicate of Section
      3.2 and ignores every frame that does not;

   *  sends an Introduction before any other frame after boot, and an
      Announcement within two seconds or on request to capability
      0x0000;

   *  answers every Request addressed to it individually with a Response
      or an Error; a group-addressed Request is not answered, except
      capability 0x0000 (Section 5.15);

   *  discards a duplicate without executing it; and

   *  implements capability 0x0000, the address assignment capabilities
      0x0001 and 0x0002, and at least one capability of its own.

16.2. Engine

   A conforming engine:

   *  builds addresses and parses the header as above;

   *  handles Introduction and Announcement idempotently, including a
      repeat after reconnection;

   *  implements Data, Request, Response and Error;

   *  retains a capability list across a disconnect; and

   *  discards an unparseable frame silently.

16.3. Binding

   A conforming binding states and honours the facts of Section 11.1 and
   carries the protocol name in the manner described for it.

16.4. Relay

   An optional relay conforms when it forwards frames without altering a
   header field, preserves order per source, and never answers on a
   device's behalf.  A component that rewrites addresses is a proxy, not
   a relay, and is out of scope.

16.5. Optional Features

   Optionality is per message type, and the answer for an absent one is
   defined by the type rather than left to the implementation:

      +------------+-----------------------------------------------+
      | Type       | If the receiver does not implement it         |
      +------------+-----------------------------------------------+
      | 0x9        | ignore                                        |
      | 0xB        | answer 0x0B Not implemented                   |
      | 0xD        | answer 0x0B with transfer_id as correlation   |
      | all others | mandatory                                     |
      +------------+-----------------------------------------------+

              Table 10: Optional Features

   A sender that opens a stream or starts a transfer therefore receives
   a positive indication when the feature is absent, rather than silence.
   Everything else is required of every conforming implementation.

17. Implementation Guidance

   This section is informative.  It records the defects implementers are
   most likely to introduce, in order of frequency in review.

17.1. Parsing

   Parse the first octet before anything else.  Reject version values
   other than 1 and type 0x0.  Read the flags, then walk forward: a
   struct overlay works because every field is fixed, and the only
   optional field is the timestamp, whose presence is known from the
   flags before it is read.

   Do not trust the length until the payload has arrived.  A frame is
   complete when 17 + (6 if TIMESTAMP) + length octets have been
   consumed.  Anything less is truncated and discarded without a reply.

17.2. Device State Machine

   boot -> introduce -> announce -> operate -> (unavailable | silence)

   From operate, a device may announce again (on request or after a
   capability change) and continue operating.  A reboot returns to boot
   with a new boot_id and sequence zero.

17.3. Engine State Machine

   per source:

   unknown -> introduced (0x1) -> announced (0x2) -> tracked
   tracked -> stale (binding timeout) -> tracked (0x1 again)
   tracked -> forgotten (operator or binding policy)

   A change of boot_id moves the source back to introduced and resets
   sequence and duplicate state.

17.4. Common Defects

   Address matching.  Treating a zero field as a literal, so a device
   rejects a type-wide command.  Test all four forms.

   Bit order.  Reading the version from the low nibble.  The version is
   bits 7-4.

   Endianness.  Writing a length or a timestamp little-endian.  Every
   multi-octet field is big-endian.

   Duplicate execution.  Applying a command before checking the sequence
   window.  Check first, execute second.

   Group replies.  Answering a group Request, producing a storm.  Only
   capability 0x0000 is answered, and only unicast.

   Transfer completion.  Delivering records before the checksum matches.
   Hold everything until End validates.

18. References

18.1. Normative References

   [RFC1952]  Deutsch, P., "GZIP file format specification version 4.3",
              RFC 1952, DOI 10.17487/RFC1952, May 1996,
              <https://www.rfc-editor.org/info/rfc1952>.

   [RFC2119]  Bradner, S., "Key words for use in RFCs to Indicate
              Requirement Levels", BCP 14, RFC 2119,
              DOI 10.17487/RFC2119, March 1997,
              <https://www.rfc-editor.org/info/rfc2119>.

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

   The following grammar uses the core rules of [RFC5234].  OCTET is a
   single octet; a numeric prefix is ABNF's exact repetition, so 2OCTET
   is two octets and the first is the most significant.

   ogdp-frame     = header [timestamp] payload
   header         = first-octet flags sequence destination source length
   first-octet    = OCTET
   flags          = OCTET
   sequence       = OCTET
   destination    = address
   source         = address
   address        = 6OCTET
   length         = 2OCTET
   timestamp      = 6OCTET
   payload        = *OCTET

   ; The timestamp is present only when the TIMESTAMP flag is set; when
   ; absent, the payload begins immediately after length.  "length" is the
   ; number of octets in "payload" and does not count header or timestamp.

   introduction   = boot-id follows
   boot-id        = 4OCTET
   follows        = OCTET

   announcement   = capability-count *(capability-id)
   capability-count = 2OCTET

   data           = capability-id *OCTET
   request        = capability-id correlation *OCTET
   response       = correlation *OCTET
   acknowledgement = OCTET
   error          = correlation error-code
   stream-open    = capability-id correlation rate
   stream-close   = capability-id reason
   transfer       = transfer-id phase transfer-body
   assign         = assign-flags *assign-value
   assign-flags   = OCTET
   assign-value   = 2OCTET
   release        = *OCTET

   capability-id  = 2OCTET
   correlation    = 2OCTET
   error-code     = OCTET
   rate           = 2OCTET
   reason         = OCTET
   transfer-id    = 2OCTET
   phase          = OCTET

   transfer-body  = begin / chunk / end / abort
   begin          = capability-id 4OCTET
   chunk          = 4OCTET *OCTET
   end            = 4OCTET 4OCTET
   abort          = OCTET

   ; transfer-body is selected by phase: 0 begin, 1 chunk, 2 end,
   ; 3 abort.  ABNF cannot express that dependency; an implementation
   ; MUST branch on phase before parsing the body.

Appendix B. Test Vectors

   Each vector is a check an implementation can run without a peer.  A
   difference in any of them is an interoperability fault.

   B.1. Parse an Introduction

   Frame (22 octets), hexadecimal:

      11 00 00
      00 00 00 00 00 00
      00 01 00 01 00 01
      00 05
      00 00 00 01 01

   Interpretation: version 1, type 0x1, flags 0, sequence 0, destination
   broadcast, source 0001 0001 0001, length 5, boot_id 1,
   announcement_follows 1.

   B.2. Address Matching

   Device address 0001 0002 0003.

      destination 0001 0002 0003  accepted
      destination 0001 0002 0000  accepted (type-wide)
      destination 0001 0000 0000  accepted (manufacturer-wide)
      destination 0000 0000 0000  accepted (broadcast)
      destination 0002 0002 0003  rejected

   B.3. Announcement Deduplication

   A 0x2 frame whose payload is

      00 04 00 01 00 02 00 02 00 00

   declares four identifiers: 1, 2, 2, 0.  The expected stored list is
   {1, 2}: the duplicate is removed and 0x0000 is ignored.

   B.4. Duplicate Frame

   Two frames from one source with the same sequence, both inside the
   window.  The second is discarded and nothing is executed.  If it
   carried ACK_REQ, an acknowledgement is repeated.

   B.5. Sequence Wrap

   Sequence 255 then 0 from one source within one boot.  Both are
   accepted and the window advances across the wrap.

   B.6. Transfer Checksum Failure

   An End phase whose crc32 disagrees with the octets received.  The
   expected reaction is an Error with correlation equal to the
   transfer_id and code 0x0A, and nothing delivered to the application.

   B.7. Unregistered Device and the Wildcard Rule

   A device at FF00 8001 1234 is addressed directly by FF00 8001 1234.
   A destination 0000 8001 1234 is invalid: a manufacturer wildcard
   requires a device wildcard, so it is never sent.  0000 8001 0000
   reaches every device of type 8001, whatever its manufacturer.

   B.8. Truncated Frame

   A declared length of 20 with only 12 octets delivered.  The frame is
   discarded silently and no error is sent.

   B.9. Duplicate Inside the Window

   After accepting 98, 99 and 100 in order, a frame with sequence 98
   again.  It is a duplicate: discarded, not executed, and acknowledged
   again if ACK_REQ was set.

   B.10. Late Arrival Inside the Window

   After accepting 100 and 102, a frame with sequence 101.  It is
   accepted as late and marked, not counted as a new frame.

   B.11. Too Old

   After accepting up to 140, a frame with sequence 100.  It is more than
   32 behind and is discarded silently.

   B.12. Resynchronisation

   Sequence 100 then 140.  Both are accepted; the window resets at 140
   and 101 to 139 are lost.

   B.13. Correlation Reuse After Timeout

   Correlation 7 times out; a new Request reuses 7.  The new request is
   accepted, and a late Response for the old one is discarded.

   B.14. Assign Manufacturer and Type

   The vectors in this group show the **capability payload only**.  A
   complete Request also carries a capability identifier and a correlation
   identifier before it (Section 5.5); here that is capability 0x0001 and
   any correlation.

   A Request to capability 0x0001 at a fully qualified address, with
   payload 03 FF 01 00 03.  Flags 3 announce both values: manufacturer
   0xFF01 and type 3.  The device answers with an empty Response and uses
   the new values in every later frame of this boot.

   B.15. Assign a Reserved Value

   If the same request asks for a manufacturer outside the unregistered
   range -- say 0x0002, which may or may not be allocated -- the device
   answers error 0x04 and its address is unchanged: assignment must stay
   inside the unregistered range.

   B.16. Release an Assignment

   A Request to capability 0x0002 with an empty payload.  The device
   answers with an empty Response and returns to its configured
   manufacturer and type.

Appendix C. Worked Example

   An engine discovers a network, reads a value and commands a type.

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

   5.  It commands every device of the type: a 0x5 addressed to
       MMMM TTTT 0000 naming capability 0x0101.  No device answers; each
       applies it or ignores it.

Appendix D. Changes Since draft-ogdp-protocol-00

   Revision -05.  The fifth review round added controller-assigned
   addressing.

   *  Capability IDs 0x0000 to 0x000F are reserved for the protocol.
      0x0001 assigns a manufacturer and/or type, 0x0002 releases the
      assignment; devices MUST implement both.

   *  Assigned values come from the unregistered range -- manufacturer
      0xFF00 to 0xFFFE, never a registered manufacturer -- so a controller
      cannot impersonate a registered product.  The device uses them in
      its source address, and others use them in the destination; they
      last until the device next enters Boot, release or reassignment, and
      change addressing only.

   *  Assignment is unauthenticated by design; interpretation under an
      assigned pair is the controller's mapping, not the registry's.

   Revision -04.  The fourth review round resolved the following.

   *  The unregistered example in B.7 uses FF00, not the reserved FFFF.

   *  Correlation and duplicate state are keyed by the peer identity of
      Section 10.1, including the binding association when SOURCE_OMITTED
      is used; "per source" became "per peer" throughout.

   *  Error 0x05's class is completed.

   *  Optional features have one defined behaviour per message type;
      ignoring and answering 0x0B are no longer alternatives.

   *  The terms fully qualified address and partially qualified address
      are defined and used in Section 3.

   Revision -03.  The third review round resolved the following.

   *  0x0000 is a wildcard in every field and is never a device's value.
      Unregistered devices use manufacturer 0xFF00 to 0xFFFE, reserved
      permanently and never allocated, so an unregistered address cannot
      later collide with a registered one.  Destination shapes with a
      wildcard manufacturer or type require a wildcard device, and the
      type-only form 0000 TTTT 0000 is defined.

   *  The timestamp keeps its six-octet field but loses the clock
      semantics: time_origin and boot_wall_ms are removed from the
      Introduction.  The spec list must declare the epoch and resolution,
      and OGDP guarantees nothing about accuracy, synchronisation,
      monotonicity or comparability.

   *  BLE assigns and freezes the service and both characteristic UUIDs,
      with the device-to-engine and engine-to-device split.

   Revision -02.  The second review round resolved the following; none
   of it adds a protocol responsibility or gives a capability meaning.

   *  The manufacturer field was made literal, so an unregistered device
      could be addressed individually.  Superseded by -03, which restores
      the wildcard and gives unregistered devices a reserved manufacturer
      range instead.

   *  Capability identifiers are no longer scoped by address.  Any
      capability may be used with any addressing, and a device that does
      not implement one ignores a group-addressed frame naming it.  The
      0x09 error is withdrawn.

   *  A reserved flag bit is ignored, never treated as malformed.

   *  An announcement whose length disagrees with its count is discarded
      silently, because it carries no correlation.

   *  Peer identity, and therefore duplicate and correlation state, is
      the binding association when SOURCE_OMITTED is used.  boot_id is
      stored per peer and applied to later frames; the initial-frame case
      is defined.  The 32-bit shift at d = 31 is specified through a
      64-bit intermediate.

   *  Transfers have an aggregate memory bound in addition to the
      per-transfer and per-capability limits.

   *  The hello is specified byte for byte, and on UDP it precedes every
      datagram; the UDP maximum frame becomes 1,447.

   *  Optional features have a defined answer per type, including a
      positive 0x0B for an unsupported Transfer.

   Revision -01.  The first review round resolved the following.  It does
   not add a protocol responsibility, a message type or any meaning to a
   capability.

   *  Duplicate detection now has a precise algorithm covering
      out-of-order, late, too-old and resynchronising frames, and
      acknowledgement matching is defined.

   *  Correlation lifecycle is defined for simultaneous requests,
      out-of-order responses, timeout, reuse, reboot and lost
      connectivity, and a Response needs no capability identifier.

   *  Unregistered devices must use type 0x8000 to 0xFFFF and a random
      device number; allocation is documented as administrative only.
      (Revised by -03: unregistered devices use manufacturer 0xFF00 to
      0xFFFE, and the type range no longer applies.)

   *  Transfers have a 16 MiB maximum, one per sender and capability,
      timeouts and cleanup, rules for overlapping chunks, transfer
      identifier reuse, and an explicit statement that the CRC is not
      security.

   *  Bindings state a maximum frame size, whether they fragment, and how
      they reassemble; receivers may not allocate from an untrusted
      length; oversized and incomplete frames have defined handling.

   *  Security wording separates what a binding provides from what the
      protocol does, states that OGDP defines no authorisation, and moves
      actuator and group-command restrictions to implementation guidance.

   *  Editorial: conformance reconciles group-addressed Requests, the
      announcement length must match its count, SOURCE_OMITTED is
      forbidden for relayed or multiplexed devices, keep-alive is
      justified, extended type allocation is confirmed as deliberate, and
      version evolution is stated.

Acknowledgements

   The design borrows heavily from the addressing model of CANopen and
   the registry economics of pid.codes, and from the discipline of
   MAVLink and CTAP2 in keeping a message layer small.

Authors' Addresses

   OGDP Project
   Email: odskee@protonmail.com
