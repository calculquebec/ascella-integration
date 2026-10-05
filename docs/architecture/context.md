# Context of Conceptualization

## Problem Space Characterization

This section defines the problem area(s), current and projected situations, the stakeholders involved, and the value those stakeholders expect to receive from the solution. It also defines the constraints, complexities of the problems and the risks associated with the solution.

### Problem Area(s)

Researchers outside Calcul Québec's ecosystem need to access Ascella, a photonic quantum computer operated within Calcul Québec's infrastructure, through Quandela's existing cloud platform. Calcul Québec's HPC infrastructure is not ordinarily exposed for direct access from external services or users, creating a need to reconcile external quantum-computing access with the security, reliability and operational constraints of the HPC environment. The integration should preserve, as far as practicable, the existing Quandela user experience and interfaces.

Researchers within Calcul Québec's ecosystem need to execute workflows that combine conventional HPC resources with Ascella quantum-computing resources. The integration creates a need for efficient interaction between workloads executing within the HPC environment and the quantum-computing infrastructure, particularly where communication latency, resource-access priority and workflow integration affect execution. The integration should preserve, as far as practicable, the researchers' existing HPC and Quandela usage patterns.

### Current and Projected Situations

Currently, Calcul Québec provides quantum and conventional HPC resources within an infrastructure designed primarily for researchers operating inside its ecosystem, while Quandela provides users with access to its quantum computing resources through its existing cloud platform and associated HTTP-based interfaces. With the integration of Ascella into Calcul Québec's infrastructure, two usage situations must be supported. External researchers using Quandela's platform will need to access Ascella while continuing to interact with the quantum resource through the existing Quandela user experience, despite the resource being hosted within Calcul Québec's controlled HPC environment. At the same time, researchers operating within Calcul Québec's ecosystem will need to execute hybrid workflows in which conventional HPC workloads interact with Ascella during execution.

The projected situation is therefore one in which Ascella is integrated into Calcul Québec's infrastructure while remaining accessible through both usage paths. External researchers can access the quantum computer through Quandela's cloud platform without significant changes to their existing interaction model, while internal researchers can incorporate Ascella into hybrid HPC–quantum workflows with access characteristics suitable for tightly integrated execution. This projected environment must accommodate the differing access boundaries and operational needs of the two user populations while preserving the security, reliability, performance, and usability expectations associated with the existing Calcul Québec and Quandela environments.

### Stakeholders

The primary stakeholders in this context are:

- **External Researchers**: Users of Quandela's cloud platform who require access to Ascella for quantum computing tasks. They expect a seamless experience using Quandela's cloud and authentication mechanisms, without needing an account or direct access to Calcul Québec's HPC infrastructure.
- **Internal Researchers**: Users within Calcul Québec's ecosystem who need intend to execute quantum computing tasks on Ascella, through Calcul Québec's HPC infrastructure. They expect to be able to integrate Ascella into their existing workflows, with the benefit of tightly coupled execution between conventional HPC and quantum computing resources.
- **Calcul Québec**
- **Quandela**

## Architecture Objectives & Success Criteria

### TODO

## Solution Space Characterization

### TODO

