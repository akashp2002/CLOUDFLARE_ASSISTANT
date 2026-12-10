---
title: Shutdown season- the Q2 2025 Internet disruption summary
url: https://blog.cloudflare.com/q2-2025-internet-disruption-summary/
date: 2025-07-22
---

# Shutdown season: the Q2 2025 Internet disruption summary

This post is also available in Deutsch, Español, Français, 日本語, 한국어, 繁體中文, 简体中文, and Nederlands.

Cloudflare’s __network__ currently spans more than 330 cities in over 125 countries, and we interconnect with over 13,000 network providers in order to provide a broad range of services to millions of customers. The breadth of both our network and our customer base provides us with a unique perspective on Internet resilience, enabling us to observe the impact of Internet disruptions at both a local and national level, as well as at a network level.

As we have noted in the past, this post is intended as a summary overview of observed and confirmed disruptions, and is not an exhaustive or complete list of issues that have occurred during the quarter. A larger list of detected traffic anomalies is available in the __Cloudflare Radar Outage Center__. Note that both bytes-based and request-based traffic graphs are used within the post to illustrate the impact of the observed disruptions — the choice of metric was generally made based on which better illustrated the impact of the disruption.

In our __Q1 2025 summary post__, we noted that we had not observed any government-directed Internet shutdowns during the quarter. Unfortunately, that forward progress was short-lived — in the second quarter of 2025, we observed __shutdowns__ in Libya, Iran, Iraq, Syria, and Panama. The Internet’s reliance on a stable electric grid was made abundantly clear during the quarter, with a massive __power outage__ impacting Spain and Portugal disrupting connectivity within those countries. Fiber optic __cable cuts__ impacted providers in Haiti and Malawi, major North American providers saw __technical problems__ disrupt Internet traffic, and a Russian provider was once again targeted by a significant __cyberattack__, knocking the network offline. Unfortunately, official attribution of an Internet outage’s root cause isn’t always available — and we observed several significant, yet __unexplained__, Internet outages during the quarter.

## Government-directed shutdowns

### Libya

On May 16, Internet disruptions were observed across multiple __Libyan__ network providers, with connectivity reportedly shut down in response to __public protests__ against the Government of National Unity. Starting at 13:30 UTC (15:30 local time), traffic dropped by more than 50% as compared to the prior week at __Libyan International Company for Technology (AS329129)__, __Giga Communication (AS328539)__, __Aljeel Aljadeed for Technology (AS37284)__, and __Awal Telecom (AS328733)__, with the latter experiencing a complete outage. Lower traffic volumes were observed until around 00:00 UTC (02:00 local time), with traffic restoration occurring within an hour or so on either side. Giga Communication (AS328539) experienced a second disruption on May 17 between 02:00 - 11:30 UTC (04:00 - 13:30 local time).

### Iran

Multiple Internet shutdowns occurred in __Iran__ in June following Israel’s initial __attacks on the country’s nuclear sites__. The first, on June 13, occurred between 07:15 - 09:45 UTC (10:45 - 13:15 local time). Iran’s Ministry of Communications __issued a statement__ that announced the shutdown: “*In light of the country's special circumstances and based on the measures taken by the competent authorities, temporary restrictions have been imposed on the country's Internet. It is obvious that these restrictions will be lifted once normal conditions are restored.*” This shutdown order impacted network providers including __FanapTelecom (AS24631)__, Rasana (__AS205647__ and __AS31549__), __MCCI (AS197207)__, and __TCI (AS58224)__, as well as others.

On June 17, Internet connectivity was again restricted, this time __reportedly in an effort to “ward off cyber attacks”__, according to a government spokesperson. This second round of shutdowns began at 17:30 local time (14:00 UTC), impacting multiple networks. Traffic recovered at 15:30 UTC (19:00 local time) on __FanapTelecom (AS24631)__ and __Pars Online (AS16322)__, at 20:00 UTC (23:30 local time) on __MCCI (AS197207)__ and __IranCell (AS44244)__, at 22:00 UTC on June 17 (01:30 on June 18 local time) on __RighTel (AS57218)__, and at 06:00 UTC on June 18 (09:30 local time) on Rasana (__AS31549__ and __AS205647__).

During these initial Internet shutdowns, incoming Internet traffic was __reportedly__ also blocked, and user access was limited to Iran’s domestic __“National Information Network” (NIN)__.

Just a day later, on June 18, an extended third shutdown was put into place, this one lasting from 12:50 UTC (16:20 local time) through 05:00 UTC (08:30 local time) on June 25. Once again, the shutdown was __reportedly implemented as a means of protecting against cyberattacks__, with a government spokesperson commenting “*We have previously stated that if necessary, we will certainly switch to a national internet and restrict global internet access. Security is our main concern, and we are witnessing cyberattacks on the country’s critical infrastructure and disruptions in the functioning of banks. Many of the enemy’s drones are managed and controlled via the internet, and a large amount of information is exchanged this way. A cryptocurrency exchange was also hacked, and considering all these issues, we have decided to impose Internet restrictions.*” This shutdown resulted in a near-complete loss of traffic through 02:00 UTC (05:30 local time) on June 21, when some traffic recovery was observed, though at levels remaining well-below pre-shutdown volumes. Traffic from this partial recovery settled into a consistent cycle for several days, until returning to expected levels on June 25. The same network providers impacted by the previous shutdowns were affected by this one as well.

### Iraq

Consistent with measures taken over the past several years (__2024__, __2023__, __2022__), governments in __Iraq__ again implemented regular Internet shutdowns in an effort to prevent cheating on national exams. (We say “governments” here because the shutdowns took place both in the main part of the country and in the Iraqi Kurdistan region in the northern part of the country.)

Occurring between 03:00 - 05:00 UTC (__06:00 - 08:00 local time__) at the request of the Ministry of Education, the shutdowns in the main part of the country started on May 20 and ran through June 4 for middle school exams, and from June 14 until July 3 for __preparatory school exams__. Network providers that implemented the shutdowns included __Earthlink (AS199739)__, __Asiacell (AS51684)__, __Zainas (AS59588)__, __Halasat (AS58322)__, and __HulumTele (AS203214)__.

In the Kurdistan region, the shutdowns began June 1, and ran through July 6, __taking place between 03:30 - 04:30 UTC (06:30 - 07:30 local time)__ on Wednesdays and Sundays. Network providers that implemented the shutdowns included __IQ Online (AS48492)__, __KorekTel (AS59625)__, __Newroz Telecom (AS21277)__, and __KNET (AS206206)__.

### Syria

As Iraq does, __Syria__ also implements nationwide Internet shutdowns to prevent cheating on exams, and has been doing so for several years (__2021__, __2022__, __2023__, __2024__). However, in contrast to previous years, in 2025, the government only ordered the cutoff of cellular connectivity, with a __published statement__ noting (translated) “*As part of our commitment to ensuring the integrity of public examinations and safeguarding the future of our dear students, and based on our national responsibility to secure a fair and transparent examination environment,  a temporary cellular communications blackout will be implemented in areas near examination centers across the Syrian Arab Republic. … The cellular communications blackout will be implemented exclusively within the narrowest possible geographical and timeframe, during the time students are in exam halls.*”

During the second quarter, the shutdowns associated with the “Basic Education Certificate” took place on June 21, 24, and 29 between 05:15 - 06:00 UTC (08:15 - 09:00 local time). Exams and associated shutdowns for the “Secondary Education Certificate” are scheduled to take place between July 12 and August 3.

Because these shutdowns only impacted mobile connectivity, they only resulted in a partial drop in announced IP address space, as opposed to a more complete loss __as seen in previous years__.

### Panama

On June 21, an __X post__ from __ASEP Panamá__ (the telecommunications regulating agency) announced that (translated) “*...in compliance with Cabinet Decree No. 27 of June 20, 2025, and by formal instruction from the Ministry of Government, the temporary suspension of mobile telephony and residential internet services in the province of Bocas del Toro has been coordinated.*” The suspension, according to the post, was supposed to be in place until June 25, however a __subsequent X post__ noted that it would be extended until Sunday, June 29, 2025.

The suspension of Internet connectivity was __implemented in response to__ protests and demonstrations against reforms to the Social Security Fund, retirement, and pensions, specifically in the province of Bocas del Toro.

The graph below shows an effective loss of traffic from __Cable Onda (AS18809)__ in Bocas Del Toro, __Panama__ around 03:30 UTC on June 21 (22:30 local time on June 20), recovering around 06:00 UTC (01:00 local time) on June 30. The recovery is in line with the __final related X post__ from ASEP, which noted (translated) “*... Internet and cellular telephone services in the province of Bocas del Toro have been restored as of 12:01 a.m. on Monday, June 30…*”.

## Power outages lead to Internet outages

### Portugal & Spain

The big power outage story during the second quarter was the massive outage across much of __Portugal__ and __Spain__ on April 28. The impact of the event was covered in detail in the __ How the April 28, 2025, power outage in Portugal and Spain impacted Internet traffic and connectivity blog post__, which explored shifts in traffic at a country/network/regional level, as well as how the power outage impacted network quality and announced IP address space.

In Portugal, Internet traffic dropped as the power grid failed — when compared with the previous week, traffic fell ~50 % immediately and within five hours it was ~90% below the week before.

In Spain, Internet traffic dropped as the power grid failed, with traffic immediately dropping by around 60% as compared to the previous week, falling to approximately 80% below the previous week within the next five hours.

In both countries, traffic returned to expected levels around 01:00 local time (midnight UTC) on April 29. More details about the outage can be found in the blog post linked above.

### Morocco

It appears that __Morocco__ may have also been impacted in some fashion by the Portugal/Spain power outage, or at least Orange Maroc was. In a __post on X__, the provider stated (translated) “*Internet traffic has been disrupted following a massive power outage in Spain and Portugal, which is affecting international connections.*” __Traffic from the network (AS36925)__ fell sharply around 12:00 UTC (13:00 local time), 90 minutes after the power outage began, with a full outage beginning around 15:00 UTC (16:00 local time). Traffic returned to expected levels around 23:30 UTC on April 28 (00:30 local time on April 29).

### Puerto Rico

__Genera PR__, a power company in __Puerto Rico__, __posted on X__ on April 16 that they had (translated) *“...experienced a massive power outage across the island due to the unexpected shutdown of all generating plants, including those of Genera PR and other private generators. This situation has caused a significant disruption to electrical service…*” __Luma Energy__, the private power company that is responsible for power distribution and power transmission in Puerto Rico, __published their own X post__ that stated (translated) “*Approximately at 12:40pm, an event was recorded that affects the service island-wide.*”

Although the reported power outage was “massive” and “island-wide”, it did not have an outsized impact on Puerto Rico’s Internet traffic, which __initially dropped by about 40%__. Over the next several days, both companies published multiple updates to their X accounts detailing the progress being made in restoring service. By 15:00 UTC (11:00 local time) on April 18, traffic had returned to expected levels, in line with a post from Luma Energy that noted (translated) “*As of 10:00 a.m. on April 18, and thanks to LUMA’s extraordinary response and the tireless efforts of the island’s workforce—in coordination with the Puerto Rico government and generating companies—LUMA has restored electric service to 1,450,367 customers, representing 98.8% of total customers, in less than 38 hours since the island-wide outage began.*”

As seen in the graphs below, the power outage not only impacted end-user connectivity, driving the observed drop in traffic, but also had some impact on local Internet infrastructure, with some disturbance visible to announced IP address space.

### Saint Kitts and Nevis

A __Facebook post__ from __SKELEC (The St. Kitts Electricity Company)__ on May 9 alerted customers on __St. Kitts and Nevis__ that “*...a fault developed at our Needsmust Power Plant resulting in an island wide outage. Restoration has begun, and complete restoration will be in two hours.*” The post was published at 17:31 UTC (13:31 local time), approximately 30 minutes after the island’s Internet traffic initially dropped. Traffic recovery initially began around 17:45 UTC (13:45 local time), well within the two-hour estimate for complete power restoration. However, Internet traffic did not fully return to expected levels until 20:15 UTC (16:15 local time).

### North Macedonia

On May 18, it was __reported__ that “*High voltages in the regional 400 kV network amid low consumption caused a short-term outage in  North Macedonia's 110 kV transmission network…*”, according to state-owned power company 

__MEPSO__. While the outage reportedly impacted most of the country, MEPSO also noted that the country’s power supply was normalized within an hour after the outage began. Although brief, the power outage caused the country’s Internet traffic to drop by nearly 60% as compared to the previous week during the disruption, which occurred between 03:00 - 04:45 UTC (05:00 - 06:45 local time).

### Maldives

On June 1, Internet traffic in the __Maldives__ dropped by nearly half as compared to the previous week when a __widespread power outage__ affected the Greater Malé region. Local Internet service providers including __Ooredoo__ and __Dhiraagu__ took to social media to warn subscribers of potential interruptions to both fixed and mobile broadband connections. At a country level, Internet traffic was disrupted between 07:30 - 13:00 UTC (12:30 - 18:00 local time).

The power outage also had a nominal impact on Internet infrastructure, as announced IPv4 address space saw a nominal drop (from 355 to 350 /24s) that began shortly after the initial drop in traffic was observed, but returned to normal as the disruption ended.

### Curaçao

A near-complete Internet outage at provider __Flow Curaçao (AS52233)__ on June 14-15 __sparked outrage__ and __demands for answers__ by the country’s telecommunications regulator. Flow’s Internet traffic dropped significantly at 18:00 UTC (14:00 local time) on June 14, falling further in the following hours. Signs of recovery became visible around 11:00 UTC (07:00 local time) on June 15, with more complete recovery occurring at 14:00 UTC (10:00 local time). A __Facebook post from Flow Barbados__, posted on June 18, referenced a local disruption that began on June 14, but pointed at a commercial power outage at one of their key regional network facilities in Curaçao, which was likely the driver of this Internet outage.

## Fiber optic cable damage

### Digicel Haiti

Two instances of damage to its fiber optic infrastructure caused a complete Internet outage at __Digicel Haiti (AS27653)__ as of 21:00 UTC (17:00 local time) on May 28, according to a (translated) __X post__ from the company’s Director General. The cable damage took the network completely off the Internet, as announced IPv4 and IPv6 address space also dropped to zero. Digicel Haiti remained offline until 00:45 on May 29 (20:45 local time on May 28), when both traffic and announced IP address space returned to expected levels.

### Airtel Malawi

__Airtel Malawi (AS37440)__ experienced a 90-minute Internet outage on June 24, __caused by ongoing vandalism on their fiber network__. Although traffic effectively disappeared between 12:30 - 14:00 UTC (14:30 - 16:00 local time), the network remained at least partially online as at least some of the network’s IPv4 address space continued to be announced to the Internet.  Announced IPv6 address space, however, fell to zero during the duration of the outage.

## Technical problems

### Bell Canada

A __router update__ gone awry disrupted Internet service for __Bell Canada (AS577)__ customers in Ontario and Quebec on May 21. An __initial X post from the provider__, posted at 13:52 UTC (09:52 local time), alerted customers to the service interruption. The post trailed the start of the disruption by approximately a half hour, as traffic dropped around 13:15 UTC (09:15 local time), falling by as much as 70% as compared to the same time a week prior. Request traffic to Cloudflare’s __1.1.1.1 DNS Resolver__ also saw a significant drop. A negligible decline in __announced IPv4 address space__ was also observed.

The disruption was fairly short-lived, with traffic returning to expected levels just an hour later. A subsequent __X post__ confirmed that services had been fully restored by 15:00 UTC (11:00 local time), with __another post__ noting that the initial update had been rolled back quickly to restore service. 

### Lumen/CenturyLink

Across parts of the __United States__, __Lumen/CenturyLink (AS209)__ customers experienced a widespread Internet service disruption on June 19. Traffic volumes dropped by over 50% as compared to the prior week starting around 21:45 UTC. The disruption only lasted a couple of hours, with traffic returning to normal by 00:00 UTC on June 20.

Social media posts from affected subscribers suggested that the problem might have been DNS related, as those that switched their DNS resolver to Cloudflare’s __1.1.1.1__ were once again able to access the Internet. The graph below shows that traffic to 1.1.1.1 from Lumen/CenturyLink exceeded levels seen the previous week as the disruption began, and remained elevated through June 20. Problems with an Internet service provider’s DNS resolver can appear to subscribers like an Internet outage, as they become unable to access anything requiring a DNS lookup (effectively, all Internet resources), ultimately resulting in a drop in traffic to those resources (from the affected user base), as seen in the graph above.

## Cyberattack impact

### ASVT (Russia)

__Russian__ Internet provider __ASVT (AS8752)__ was __reportedly__ targeted by a major DDoS attack that resulted in a multi-day complete Internet outage. This attack followed one __targeting Russian provider Nodex__ (__AS29329__) in March, which also caused a complete service outage. __Reaching__ 70.07 Gbps/6.92 million packets/second, the attack caused traffic to drop to near zero around 05:00 UTC on May 28 (08:00 Moscow time), with the effective outage lasting for approximately 10 hours. Although traffic began to return around 15:00 UTC (18:00 Moscow time), it remained below expected levels throughout the following week.

Interestingly, query volume to Cloudflare’s 1.1.1.1 DNS Resolver from ASVT saw a rapid increase as traffic began to return after the initial outage, and remained elevated throughout the duration of the disruption. It isn’t clear whether the increase could be related to problems with ASVT’s native DNS resolver during the attack, forcing users to seek alternative resolvers, or if it could be related to ASVT subscribers seeking ways around damage from the attack.

## Unexplained disruptions

### Telia Finland (April 1)

According to a (now unavailable) __“Disturbance bulletin”__ and an __associated X post__ from __Telia Finland (AS1759)__, the company acknowledged that “*A widespread disruption has been detected in the operation of mobile network data connections and fixed broadband.*” The widespread disruption resulted in a brief near-complete outage for subscribers between 06:30 - 07:15 UTC (09:30 - 10:15 local time).

Telia Finland did not disclose the cause of the disruption, but it is clear that it impacted IPv4 connectivity, as seen in the graph below showing announced IPv4 address space. (__Announced IPv6 address space__ did not see any change.) This loss of IPv4 connectivity resulted in a concurrent spike in the share of traffic from Telia Finland over IPv6 — normally below 5%, it spiked above 30% during the disruption. Request traffic __to Cloudflare’s 1.1.1.1 resolver from Telia Finland__ also spiked at that time.

### SkyCable

Around 19:15 UTC on May 7 (03:15 local time on May 8), subscribers of __SkyCable (AS23944)__ in the __Philippines__ experienced a complete Internet outage. Internet traffic from the network dropped to zero, as did announced IPv4 address space. The disruption lasted until 03:00 UTC on May 8 (11:00 local time), and SkyCable did not publish any information regarding the cause of the eight-hour service outage.

### TrueMove H

On May 22, __Thai__ mobile provider __TrueMove H (AS132061)__ __suffered a nationwide outage__, impacting connectivity for subscribers. The provider __acknowledged and apologized__ for the disruption, but did not provide an official reason for the outage. (An __article__ in the local press reported “*that the outage was caused by technical errors on True’s computer servers*” and also stated that others suggested that “*the problem might have been caused by an error on True’s DNS servers*”.)

At 03:00 UTC (10:00 local time), traffic initially dropped by over 80% as compared to the prior week. Almost immediately, traffic began to slowly recover, and returned to expected levels around 08:00 UTC (15:00 local time). A brief __partial drop in announced IPv4 address space was also observed__ during the first hour of the disruption.

### Digicel Haiti

Two days after experiencing __an outage due to cable damage__, __Digicel Haiti (AS27653)__ experienced another complete outage on May 30. In contrast to the previous outage, no additional information about this one was published on social media by __Digicel Haiti__ or its __Director General__. The network effectively disappeared from the Internet at 14:15 UTC (10:15 local time), with both traffic and announced IP address space (IPv4 & IPv6) dropping to zero. The outage lasted nearly three hours, with traffic and announced IP space all returning around 17:00 UTC (13:00 local time).

### Syria

On June 10, an Internet outage in __Syria__ __reportedly__ affected the ADSL landline network across multiple provinces. Traffic dropped by as much as two-thirds below the same time the previous week at 08:15 UTC (11:15 local time), with the disruption lasting two hours. Announced IPv4 address space also fell during the course of the outage, indicating a potential infrastructure issue. However, as seen below, request volume from Syria to Cloudflare’s 1.1.1.1 DNS resolver was also elevated during the outage. This behavior has been observed in the past during government-directed shutdowns of Internet connectivity in Syria, when traffic can leave the country, but not return. There was no other indication that this outage was due to an intentional shutdown, but no official explanation for the disruption was available.

## Conclusion

Government-directed Internet shutdowns returned with a vengeance in the second quarter, and that trend continues into the third quarter, though the latest ones have been exam-related, and not driven by protests. And while power-outage related Internet disruptions have frequently been observed in the past, often in smaller countries with less stable infrastructure, the massive outage in Spain and Portugal on April 28 reminds us that much like the Internet, electrical infrastructure is often interconnected across countries, meaning that problems in one can potentially cause significant problems in others.

The Cloudflare Radar team is constantly monitoring for Internet disruptions, sharing our observations on the __Cloudflare Radar Outage Center__, via social media, and in posts on __blog.cloudflare.com__. Follow us on social media at __@CloudflareRadar__ (X), __noc.social/@cloudflareradar__ (Mastodon), and __radar.cloudflare.com__ (Bluesky), or contact us via email.