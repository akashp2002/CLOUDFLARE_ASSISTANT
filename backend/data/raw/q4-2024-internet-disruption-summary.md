---
title: A diversity of downtime: the Q4 2024 Internet disruption summary
url: https://blog.cloudflare.com/q4-2024-internet-disruption-summary/
date: 2025-01-28
---

# A diversity of downtime: the Q4 2024 Internet disruption summary

This post is also available in Deutsch, Español, Français, 日本語, 한국어, 繁體中文, 简体中文, Português, and Nederlands.

Cloudflare’s network spans more than 330 cities in over 120 countries, where we interconnect with over 13,000 network providers in order to provide a broad range of services to millions of customers. The breadth of both our network and our customer base provides us with a unique perspective on Internet resilience, enabling us to observe the impact of Internet disruptions at both a local and national level, as well as at a network level.

As we have noted in the past, this post is intended as a summary overview of observed and confirmed disruptions, and is not an exhaustive or complete list of issues that have occurred during the quarter. A larger list of detected traffic anomalies is available in the __Cloudflare Radar Outage Center__.

In the third quarter we covered quite a few __government-directed Internet shutdowns__, including many intended to prevent cheating on exams. In the fourth quarter, however, we only observed a single __government-directed shutdown__, this one related to protests. Terrestrial __cable cuts__ impacted connectivity in two African countries. As we have seen multiple times before, both unexpected __power outages__ and rolling power outages following __military action__ resulted in Internet disruptions. __Violent storms and an earthquake__ predictably caused Internet outages in the affected countries. And unexpected issues with __maintenance__ efforts caused outages at two European providers, while Verizon customers in several US states experienced a brief but __unexplained__ outage.

## Cable cuts

### Rwanda

On October 1, local mobile provider __MTN Rwanda (AS36890)__ __published a post on X__ alerting subscribers of a double fiber cut in __Tanzania__ and __Uganda__ that may impact connection quality. As a result of these fiber cuts, Internet traffic began to drop sharply after 12:45 local time (10:45 UTC), with a full outage visible between 13:15 - 13:30 local time (11:15 - 11:30 UTC). Traffic then began to rapidly recover, recovering to expected levels around 19:00 local time (17:00 UTC). Several hours later, MTN Rwanda __published a followup post__ confirming that all services had been restored.

The __African Undersea and Terrestrial Fibre Optic Cables (AfTerFibre) map__ shows that in addition to connecting with networks to the north and south in Tanzania and Uganda, it appears that connections are also available through networks to the west in the __Democratic Republic of the Congo (DRC)__. However, __MTN Rwanda’s upstream providers and/or peers__ may not be routing traffic through DRC-based networks, meaning that they couldn’t be used as a backup path when the apparently simultaneous fiber cuts occurred.

### Niger

On November 30, local mobile provider __Airtel Niger (AS37531)__ __posted a thread of messages__ on X apologizing for Internet service disruptions, explaining that (translated) “*Indeed, due to a simultaneous interruption on the national optical fiber on the Niamey-Dosso, Niamey-Balleyara exits, our internet services are completely interrupted throughout the territory, beyond our control.*” These simultaneous fiber cuts resulted in a near complete outage between 17:30 local time (16:30 UTC) on November 29 until 19:45 local time (18:45 UTC) on November 30.

It seems unusual that the message thread was not posted until after the outage was resolved. It is possible that Airtel Niger themselves had no backup connectivity, and could not post an update until connectivity was restored. Alternately, given that the first post of the thread starts with “*[COMMUNIQUÉ IMPORTANT📢]*” (“*[IMPORTANT PRESS RELEASE 📢 ]*”), it is possible that the alert and apology was communicated through more official channels, such as Airtel’s website, in a timely manner, with the thread on X simply a follow-up once Internet services were again available.

## Power outages

### Cuba

Instability in a country’s electrical infrastructure often causes widespread power outages, which, in turn, disrupt Internet connectivity. This happened on October 18 in __Cuba__, where a __post on X from the Ministry of Energy and Mines of Cuba__ noted (translated) “*Following the unexpected disconnection of the Antonio Guiteras CTE, the National Electricity System was completely disconnected at 11 a.m. today. The Unión Eléctrica is working on its restoration.*” The power outage caused Internet traffic within the country to drop by more than half within minutes (15:15 UTC). Connectivity was disrupted for approximately three-and-a-half days, as it returned to expected levels around 23:00 local time on October 21 (03:00 UTC on October 22).

The Ministry posted several status updates on October 19 and 20, covering the work being done to restore power across the country. A __final X post on October 22__ signaled the end of the power outage, proclaiming (translated) “*At 02:44 pm the National Electric System was synchronized.*”

Several weeks later, power issues again impacted Internet connectivity in Cuba. On November 6, __the Electrical Union of Cuba (Uníon Eléctrica) posted on X__ that (translated) “*14:48 hours. Strong winds caused by the intense Hurricane Rafael, cause the disconnection of the National Electric System. Contingency protocols are applied.*” The timing of this post aligns with a sharp decline in traffic observed from Cuba, which fell sharply around 14:30 local time (19:30 UTC). Over the following days, after Hurricane Rafael passed the island, the Uníon Eléctrica posted numerous updates on the restoration of electrical service. Internet traffic appeared to return to expected levels around 13:00 local time (18:00 UTC) on November 9, although full restoration of electrical services took several days longer.

On December 4, Cuba suffered its third nationwide power outage in as many months. Early that morning, the __Ministry of Energy and Mines posted on X__ that (translated) “*At 2:08 this morning, the Electrical System, SEN, was disconnected when the Antonio Guiteras thermoelectric plant went out due to the automatic tripping.*” The loss of this electrical power due to the failure of this generation plant caused a significant drop in Internet traffic from Cuba, falling approximately 60% as compared to the previous week at just before 02:15 local time (07:15 UTC). Traffic recovered to expected levels almost a day later at around 00:30 local time (05:30 UTC). This timing aligns with a __follow-on X post from the Ministry__ that announced that all units had been synchronized, signaling a restoration of electrical service.

### Guadeloupe

An article __published in The Guardian__ on October 25 noted that “*The French Caribbean island of  Guadeloupe has been left entirely without power after striking workers seized control of the territory’s power station.*” Workers entered the power station’s command room “

*and caused an emergency shutdown of all the engines*”, according to the article. The power outage caused by this “emergency shutdown” resulted in traffic dropping nearly 70% as compared to the previous week at 08:30 local time (12:30 UTC). Although “

__restored electricity supply for the 230,000 affected households was expected at 3 pm local time (19:00 UTC) at best__”, it appears that recovery took significantly longer than expected, as Internet traffic did not return to expected levels until around 22:00 local time on October 26 (02:00 UTC on October 27) . A

__press release from the government__at 11:00 local time (15:00 UTC) on October 26 gave an update on the recovery efforts, noting (translated) “

*160,000 users have had their electricity restored. The restoration of service for the 70,000 customers still cut off is continuing, with a return to normal expected over the weekend.*” It also noted that “

*76% of Orange subscribers have been able to regain their network connection. 1,800 homes are still without internet.*”

### Kenya

Power outages in __Kenya__ resulted in multiple Internet disruptions during both the __second__ and __third__ quarters of 2024. A similar event occurred during the fourth quarter as well. An __X post from Kenya Power__ contained a “Customer Alert” issued at 01:28 local time on December 18 (22:28 UTC on December 17) that informed customers that “*We are experiencing a widespread power outage affecting most of the country, except parts of Western and North Rift regions.*” This outage caused Internet traffic from the country to drop by over 70% starting just after midnight local time on December 18 (21:00 UTC on December 17). On December 18 at 07:35 local time (04:35 UTC), an __update from Kenya Power posted to X__ reported that power had been restored to all affected areas. Internet traffic from the country had recovered to near expected levels by that time as well.

## Natural disasters

### United States, Florida

At 20:30 local time on October 9 (00:30 UTC on October 10), __Hurricane Milton made landfall in Florida__ as a Category 3 storm. Damage from Milton was extensive, including flooding, downed trees and power lines, and damage to homes and businesses. The power outages and other infrastructure damage caused by the storm, coupled with evacuation from impacted areas, resulted in a notable Internet disruption at a state level. As seen in the graph below, peak traffic levels on October 10, after Milton’s arrival, were approximately 40% lower than the preceding days. As recovery and restoration efforts began over the following days, and as evacuees returned to home, school, and work, the state’s Internet traffic began to gradually increase.

This gradual recovery is also visible in the series of maps below, which illustrate cities where __Internet traffic was over 50% lower__ than the same time the prior week, with snapshots taken at 09:00 local time (13:00 UTC) on October 10, 11, and 14. On October 10, __over 70 cities__ had significantly lower traffic, while on October 14, it was just over 10 cities.

### Mayotte

On December 14, Cyclone Chido caused significant destruction on the French territory of __Mayotte__ in the Indian Ocean. Power, water, and communications infrastructure __were all damaged__, as well as homes and public facilities. Over three dozen people __were killed__, with thousands more injured. With such widespread devastation, Internet traffic from the country was also impacted, as would be expected. Chido __made landfall__ in Mayotte early in the morning on December 14, and traffic dropped sharply around 09:00 local time (06:00 UTC), causing a near-complete Internet outage. After extremely slow growth over the following week, a diurnal pattern is once again visible, with peak traffic levels continuing to gradually increase through the end of the month. As of the third week of January 2025, Mayotte’s Internet traffic continues to slowly increase, but remains well below pre-Chido levels.

### Vanuatu

A __magnitude 7.3 earthquake__ struck 24 km WNW of Port-Vila, __Vanuatu__ at 17:46 local time (01:47 UTC) on December 17. Internet traffic from the country dropped sharply almost immediately, falling nearly 90% compared to the previous week. A significant drop in announced IPv4 address space was also observed, suggesting that damage from the earthquake took core network provider infrastructure offline as well. Recovery was slow, with Internet traffic not returning to expected levels until around 23:00 local time (12:00 UTC) on December 26.

An __editorial published on The Maritime Executive__ website highlights that Vanuatu is currently reliant on the __Interchange Cable Network 1 (ICN1) submarine cable__ connection to __Fiji__ for international Internet connectivity. The editorial states that “*A fire at the cable landing station temporarily interrupted the power supply, disabling internet traffic. The connection was restored 10 days later…*” The resolution of the power outage at the cable landing station roughly aligns with traffic returning to expected levels, suggesting that this was a significant driver of the drop in traffic seen from Vanuatu after the earthquake. Starlink’s satellite Internet service provides some nominal redundancy, as __the company announced service availability__ on October 7. The __TAMTAM submarine cable__, connecting Vanuatu to __New Caledonia__, is expected to be ready for service in 2026 — once available, it will provide additional redundancy for Internet connectivity. 

## Government directed

### Mozambique

On October 25 in __Mozambique__, __mobile Internet connectivity across multiple providers was shut down__ after protests against the re-election of the ruling Frelimo party became violent. Starting around 13:00 local time (11:00 UTC), significant drops in traffic were observed across __AS30619 (__Telecomunicações de Moçambique__)__, __AS37342 (Movitel)__, and __AS37223 (Vodacom)__. Both Vodacom and Movitel experienced near complete outages almost immediately, while some traffic remained on Telecomunicações de Moçambique until just before 02:00 local time (00:00 UTC) on October 26. Connectivity was restored the morning of October 26, as traffic returned around 08:00 local time (06:00 UTC). However, after connectivity returned, some social media platforms and messaging applications __remained unavailable__.

Just over a week later, on November 3, subscribers on these mobile networks experienced another Internet shutdown. At around 20:30 local time (18:30 UTC) traffic dropped significantly on each of these networks, with connectivity disrupted for nearly 12 hours before recovering around 08:00 (06:00 UTC) the morning of November 4. Similar shutdowns (“Internet curfews”) were observed November 4-5 and November 6-7 on all three networks, and November 7-8 on Movitel and Vodacom. According to a __published report__, the country’s Minister of Transport and Communications “admitted that Internet access was restricted in order ‘to avoid the destruction of the country’”, but shifted blame to the impacted services providers, claiming that when they note misuse of their services, they can take the initiative of interrupting the services, as part of their “civil responsibility” to safeguard “the stability and welfare of the population”.

## Military action

### Syria

An Internet disruption observed in __Syria__ on November 9 may have been caused by damage from an __Israeli airstrike near Aleppo and Idlib__ reported to have taken place earlier that morning. Internet traffic from the country dropped by about 80% at around 04:00 local time (01:00 UTC), with announced IP address space from the country falling significantly at that time as well. The disruption lasted approximately four hours, with traffic and announced IP address space returning to expected levels around 08:00 local time (05:00 UTC). 

Internal analysis of city-level Internet traffic shows a similar disruption in Aleppo, suggesting that it may have been caused by the airstrike.

### Ukraine

Russian missile strikes on November 17 __targeting electrical power infrastructure__ in __Ukraine__ resulted in rolling power outages in multiple regions across the country. As we have seen multiple times throughout the nearly three-year-old conflict, these power outages result in disruptions to Internet traffic, impacting both service provider infrastructure and subscriber connectivity.

During the period between 07:30 local time (05:30 UTC) on November 17 and 02:00 local time (00:00 UTC) on November 23, __we observed lower Internet traffic as compared to the previous week__ in Odessa, Zaporizhzhia, Mykolaiv, and Sumy. Traffic in Odessa initially dropped on November 17 by around 50% as compared to the prior week, while on November 18, traffic dropped by over 20% in the other regions. Traffic largely recovered in Odessa by November 21, while __the other regions took several additional days__.

Similar attacks took place just a few days later, with __additional Russian airstrikes again targeting electrical infrastructure in Ukraine__. Once again, Ukrainian officials implemented emergency power outages, which impacted Internet traffic in multiple areas across the country. Starting around 07:00 local time (05:00 UTC) on November 28, __we observed traffic drop by as much as 65%__ as compared to the previous week in Kherson Oblast, Mykolaiv, Ternopil Oblast, Rivna, and Lviv. Traffic remained lower over the next several days, but appears to have generally recovered by December 1.

## Maintenance

### Switzerland, Salt Mobile

According to the image below, which replaced the homepage of Swiss provider __Salt Mobile (AS15796)__, reported maintenance took the network completely offline early in the morning of December 3.

The outage lasted nearly three hours, with observed traffic at or near zero, between 01:25 and 04:20 local time (00:25 - 03:20 UTC).

### Greenland, Tusass A/S

A December 10 __update from Tusass A/S__ __(AS8818, formerly TeleGreenland)__ explained why the provider experienced a complete Internet outage between 02:30 and 05:15 local time (04:30 - 07:15 UTC) that morning. The post noted “*This happened because preventive maintenance was to be done on the connections in Canada between 02:00 and 06:00 last night, but with a combined fault on our connection to Denmark we lost nationwide connectivity. Fortunately, the fault on the connection to Denmark occurred on land, and therefore easy to repair.*” The graphs below show that for the duration of the outage, traffic from the network dropped to zero, no IPv6 address space was announced, and the volume of announced IPv4 address space fell by 94%.

According to __TeleGeography’s Submarine Cable Map__, the __Greenland Connect__ cable system connects __Greenland__ to Newfoundland, __Canada__. It is possible that the fault on the connection to __Denmark__ may have occurred on the Greenland-to-__Iceland__ segment of the Greenland Connect cable system; the Iceland-to-Denmark connection is made over the __DANICE__ submarine cable.

## Unknown

### United States, Verizon

Very early in the morning of November 12, some subscribers of Verizon’s Fios Internet service experienced a disruption to their Internet connectivity. A __post to the Outages mailing list__ noted that a major multi-state Verizon Fios outage began at 12:28am EST, impacting Virginia, Washington DC, Maryland, and New Jersey, as well as parts of eastern Pennsylvania. Traffic from __AS701__, the autonomous system used by Verizon for their Fios service, dropped by approximately 30% around 00:30 Eastern time (05:30 UTC). At a state level, traffic from AS701 dropped between 50-70% in Pennsylvania, Delaware, Maryland, and Washington DC.

A subsequent post on the Outages mailing list stated that the outage was resolved everywhere at 3:23am EST (08:23 UTC). Nearly six hours after the outage ended, __Verizon Support published a post on X__ acknowledging the issue, stating “*A network issue early this morning disrupted service for some Verizon Fios customers in the Northeast for a short period of time. As soon as the issue was identified, our engineering teams quickly restored the service.*” However, they did not provide any information on what ultimately caused the service disruption.

## Conclusion

In addition to the outages and disruptions covered above, __resilient Internet connectivity__ meant that two Baltic Sea cable cuts that occurred on November 17 and 18 had minimal impact. Whether __accidental or sabotage__, the security and resiliency of submarine cable infrastructure continues to be __an important topic__. The security and resilience of terrestrial cable infrastructure, as well as other critical Internet infrastructure, must also remain top of mind to help speed recovery from storms, earthquakes, military action, and power outages.

The Cloudflare Radar team is constantly monitoring for Internet disruptions, sharing our observations on the __Cloudflare Radar Outage Center__, via social media, and in posts on __blog.cloudflare.com__. Follow us on social media at __@CloudflareRadar__ (X), __noc.social/@cloudflareradar__ (Mastodon), and __radar.cloudflare.com__ (Bluesky), or contact us via __email__.