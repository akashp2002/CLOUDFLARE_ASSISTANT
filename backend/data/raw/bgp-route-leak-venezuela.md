---
title: A closer look at a BGP anomaly in Venezuela
url: https://blog.cloudflare.com/bgp-route-leak-venezuela/
date: 2026-01-06
---

# A closer look at a BGP anomaly in Venezuela

As news unfolds surrounding the U.S. capture and arrest of Venezuelan leader Nicolás Maduro, a __cybersecurity newsletter__ examined __Cloudflare Radar__ data and took note of a routing leak in Venezuela on January 2.

We dug into the data. Since the beginning of December there have been eleven route leak events, impacting multiple prefixes, where AS8048 is the leaker. Although it is impossible to determine definitively what happened on the day of the event, this pattern of route leaks suggests that the CANTV (AS8048) network, a popular Internet Service Provider (ISP) in Venezuela, has insufficient routing export and import policies. In other words, the BGP anomalies observed by the researcher could be tied to poor technical practices by the ISP rather than malfeasance.

In this post, we’ll briefly discuss Border Gateway Protocol (BGP) and BGP route leaks, and then dig into the anomaly observed and what may have happened to cause it.

### Background: BGP route leaks

First, let’s revisit what a __BGP route leak__ is. BGP route leaks cause behavior similar to taking the wrong exit off of a highway. While you may still make it to your destination, the path may be slower and come with delays you wouldn’t otherwise have traveling on a more direct route.

Route leaks were given a formal definition in __RFC7908__ as “the propagation of routing announcement(s) beyond their intended scope.” Intended scope is defined using __pairwise__ business relationships between networks. The relationships between networks, which in BGP we represent using __Autonomous Systems (ASes)__, can be one of the following: 

- customer-provider: A customer pays a provider network to connect them and their own downstream customers to the rest of the Internet
- peer-peer: Two networks decide to exchange traffic between one another, to each others’ customers, settlement-free (without payment)

In a customer-provider relationship, the provider will announce *all routes to the customer*. The customer, on the other hand, will advertise *only the routes* from their own customers and originating from their network directly.

In a peer-peer relationship, each peer will advertise to one another *only their own routes and the routes of their downstream customers*. 

These advertisements help direct traffic in expected ways: from customers upstream to provider networks, potentially across a single peering link, and then potentially back down to customers on the far end of the path from their providers.

A valid path would look like the following that abides by the __valley-free routing__ rule: 

A **route leak** is a violation of valley-free routing where an AS takes routes from a provider or peer and redistributes them to another provider or peer. For example, a BGP path should never go through a “valley” where traffic goes up to a provider, and back down to a customer, and then up to a provider again. There are different types of route leaks defined in RFC7908, but a simple one is the Type 1: Hairpin route leak between two provider networks by a customer. 

In the figure above, AS64505 takes routes from one of its providers and redistributes them to their other provider. This is unexpected, since we know providers should not use their customer as an intermediate IP transit network. AS64505 would become overwhelmed with traffic, as a smaller network with a smaller set of backbone and network links than its providers. This can become very impactful quickly.

### Route leak by AS8048 (CANTV)

Now that we have reminded ourselves what a route leak is in BGP, let’s examine what was hypothesized  in __the newsletter post__. The post called attention to a __few route leak anomalies__ on Cloudflare Radar involving AS8048. On the __Radar page__ for this leak, we see this information:

We see the leaker AS, which is AS8048 — CANTV, Venezuela’s state-run telephone and Internet Service Provider. We observe that routes were taken from one of their providers AS6762 (Sparkle, an Italian telecom company) and then redistributed to AS52320 (V.tal GlobeNet, a Colombian network service provider). This is definitely a route leak.

The newsletter suggests “BGP shenanigans” and posits that such a leak could be exploited to collect intelligence useful to government entities.

While we can’t say with certainty what caused this route leak, our data suggests that its likely cause was more mundane. That’s in part because BGP route leaks happen all of the time, and they have always been part of the Internet — most often for reasons that aren’t malicious.

To understand more, let’s look closer at the impacted prefixes and networks. The prefixes involved in the leak were all originated by AS21980 (Dayco Telecom, a Venezuelan company):

The prefixes are also all members of the same 200.74.224.0/20 __subnet__, as noted by the newsletter author. Much more intriguing than this, though, is the relationship between the originating network AS21980 and the leaking network AS8048: AS8048 is a *provider* of AS21980. 

The customer-provider relationship between AS8048 and AS21980 is visible in both __Cloudflare Radar__ and __bgp.tools__ AS relationship interference data. We can also get a confidence score of the AS relationship using the monocle tool from __BGPKIT__, as you see here: 

`➜  ~ monocle as2rel 8048 21980`

Explanation:

- connected: % of 1813 peers that see this AS relationship

- peer: % where the relationship is peer-to-peer

- as1_upstream: % where ASN1 is the upstream (provider)

- as2_upstream: % where ASN2 is the upstream (provider)

`Data source: https://data.bgpkit.com/as2rel/as2rel-latest.json.bz2`

`╭──────┬───────┬───────────┬──────┬──────────────┬──────────────╮`

│ asn1 │ asn2  │ connected │ peer │ as1_upstream │ as2_upstream │

├──────┼───────┼───────────┼──────┼──────────────┼──────────────┤

│ 8048 │ 21980 │    9.9%   │ 0.6% │     9.4%     │ 0.0%         │

╰──────┴───────┴───────────┴──────┴──────────────┴──────────────╯

While only 9.9% of route collectors see these two ASes as adjacent, almost all of the paths containing them reflect AS8048 as an upstream provider for AS21980, meaning confidence is high in the provider-customer relationship between the two.

Many of the leaked routes were also heavily prepended with AS8048, meaning it would have been __potentially__ *less* attractive for routing when received by other networks. **Prepending** is the padding of an AS more than one time in an outbound advertisement by a customer or peer, to attempt to switch traffic away from a particular circuit to another. For example, many of the paths during the leak by AS8048 looked like this: “52320,8048,8048,8048,8048,8048,8048,8048,8048,8048,23520,1299,269832,21980”. 

You can see that AS8048 has sent their AS multiple times in an advertisement to AS52320, because by means of BGP loop prevention the path would never actually travel in and out of AS8048 multiple times in a row. A non-prepended path would look like this: “52320,8048,23520,1299,269832,21980”.

If AS8048 was intentionally trying to become a __man-in-the-middle (MITM)__ for traffic, why would they make the BGP advertisement less attractive instead of *more *attractive? Also, why leak prefixes to try and MITM traffic when you’re *already* a provider for the downstream AS anyway? That wouldn’t make much sense. 

The leaks from AS8048 also surfaced in multiple separate announcements, each around an hour apart on January 2, 2026 between 15:30 and 17:45 UTC, suggesting they may have been having network issues that surfaced in a routing policy issue or a convergence-based mishap.

It is also noteworthy that these leak events begin over twelve hours prior to the __U.S. military strikes in Venezuela__. Leaks that impact South American networks __are common__, and we have no reason to believe, based on timing or the other factors I have discussed, that the leak is related to the capture of Maduro several hours later.

In fact, looking back the past two months, we can see plenty of leaks by AS8048 that are just like this one, meaning this is not a new BGP anomaly:

You can see above in the history of Cloudflare Radar’s route leak alerting pipeline that AS8048 is no stranger to Type 1 hairpin route leaks. Since the beginning of December alone there have been **eleven route leak events** where AS8048 is the leaker.

From this we can draw a more innocent possible explanation about the route leak: AS8048 may have configured too loose of export policies facing at least one of their providers, AS52320. And because of that, redistributed routes belong to their customer even when the direct customer BGP routes were missing. If their export policy toward AS52320 only matched on __IRR-generated__ prefix list and not a *customer* BGP __community__ tag, for example, it would make sense why an indirect path toward AS6762 was leaked back upstream by AS8048. 

These types of policy errors are something __RFC9234__ and the Only-to-Customer (OTC) attribute would help with considerably, by coupling BGP more tightly to customer-provider and peer-peer roles, when supported __by all routing vendors__. I will save the more technical details on RFC9234 for a follow-up blog post.

### The difference between origin and path validation

The newsletter also calls out as “notable” that Sparkle (AS6762) does not implement __RPKI (Resource Public Key Infrastructure)__ Route Origin Validation (ROV). While it is true that AS6762 appears to have an __incomplete deployment__ of ROV and is flagged as “unsafe” on __isbgpsafeyet.com__ __because of it__, origin validation would not have prevented this BGP anomaly in Venezuela. 

It is important to separate BGP anomalies into two categories: route misoriginations, and path-based anomalies. Knowing the difference between the two helps to understand the solution for each. Route misoriginations, often called BGP hijacks, are meant to be fixed by RPKI Route Origin Validation (ROV) by making sure the originator of a prefix is who rightfully owns it. In the case of the BGP anomaly described in this post, the origin AS was correct as AS21980 and **only** the path was anomalous. This means ROV wouldn’t help here.

Knowing that, we need path-based validation. This is what __Autonomous System Provider Authorization (ASPA)__, an upcoming draft standard in the IETF, is going to provide. The idea is similar to RPKI Route Origin Authorizations (ROAs) and ROV: create an ASPA object that defines a list of authorized providers (upstreams) for our AS, and everyone will use this to invalidate route leaks on the Internet at various vantage points. Using a concrete example, AS6762 is a __Tier-1__ transit-free network, and they would use the special reserved “AS0” member in their ASPA signed object to communicate to the world that they have no upstream providers, only lateral peers and customers. Then, AS52320, the other provider of AS8048, would see routes from their customer with “6762” in the path and reject them by performing an ASPA verification process.

ASPA is based on RPKI and is exactly what would help prevent route leaks similar to the one we observed in Venezuela.

### A safer BGP, built together

We felt it was important to offer an alternative explanation for the BGP route leak by AS8048 in Venezuela that was observed on Cloudflare Radar. It is helpful to understand that route leaks are an expected side effect of BGP historically being based entirely on trust and carefully-executed business relationship-driven intent.

While route leaks could be done with malicious intent, the data suggests this event may have been an accident caused by a lack of routing export and import policies that would prevent it. This is why to have a safer BGP and Internet we need to work together and drive adoption of RPKI-based ASPA, for which __RIPE recently released object creation__, on the wide Internet. It will be a collaborative effort, just like RPKI has been for origin validation, but it will be worth it and prevent BGP incidents such as the one in Venezuela. 

In addition to ASPA, we can all implement simpler mechanisms such as __Peerlock__ and __Peerlock-lite__ as operators, which sanity-checks received paths for obvious leaks. One especially promising initiative is the adoption of __RFC9234__, which should be used in addition to ASPA for preventing route leaks with the establishing of BGP roles and a new Only-To-Customer (OTC) attribute. If you haven’t already asked your routing vendors for an implementation of RFC9234 to be on their roadmap: *please* *do*. You can help make a big difference.

*Update: Sparkle (AS6762) finished RPKI ROV deployment and  was marked safe on February 3, 2026.*