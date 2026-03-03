// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

import "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import "@openzeppelin/contracts/access/Ownable.sol";

/**
 * @title NexusToken ($NEXUS)
 * @dev Main governance and utility token for Nexus Chain
 */
contract NexusToken is ERC20, Ownable {
    uint256 public constant MAX_SUPPLY = 1_000_000_000 * 10**18;
    
    // Token distribution
    uint256 public liquidityPool;
    uint256 public nodeRewards;
    uint256 public treasury;
    uint256 public airdrop;
    
    // Mappings
    mapping(address => uint256) public stakedAmount;
    mapping(address => uint256) public lastStakeTime;
    
    // Events
    event Staked(address indexed user, uint256 amount);
    event Unstaked(address indexed user, uint256 amount);
    event RewardsClaimed(address indexed user, uint256 amount);
    
    constructor() ERC20("Nexus Token", "NEXUS") Ownable(msg.sender) {
        // Distribution percentages (in basis points)
        liquidityPool = 500000000 * 10**18; // 50%
        nodeRewards = 300000000 * 10**18;   // 30%
        treasury = 100000000 * 10**18;       // 10%
        airdrop = 100000000 * 10**18;        // 10%
        
        // Mint all tokens to this contract for distribution
        _mint(address(this), MAX_SUPPLY);
    }
    
    /**
     * @dev Initialize distribution - called after deployment
     */
    function initializeDistribution(address liquidityReceiver) external onlyOwner {
        require(liquidityPool > 0, "Already initialized");
        
        // Transfer liquidity pool (for pump.fun)
        _transfer(address(this), liquidityReceiver, liquidityPool);
        
        // Transfer treasury
        _transfer(address(this), owner(), treasury);
        
        // Airdrop pool stays here
        liquidityPool = 0;
    }
    
    /**
     * @dev Stake tokens to become a node
     */
    function stake(uint256 amount) external {
        require(amount > 0, "Cannot stake 0");
        require(balanceOf(msg.sender) >= amount, "Insufficient balance");
        
        // Claim existing rewards first
        if (stakedAmount[msg.sender] > 0) {
            _claimRewards();
        }
        
        _transfer(msg.sender, address(this), amount);
        stakedAmount[msg.sender] += amount;
        lastStakeTime[msg.sender] = block.timestamp;
        
        emit Staked(msg.sender, amount);
    }
    
    /**
     * @dev Unstake tokens
     */
    function unstake(uint256 amount) external {
        require(amount > 0, "Cannot unstake 0");
        require(stakedAmount[msg.sender] >= amount, "Insufficient staked");
        
        // Claim rewards before unstaking
        _claimRewards();
        
        stakedAmount[msg.sender] -= amount;
        _transfer(address(this), msg.sender, amount);
        
        emit Unstaked(msg.sender, amount);
    }
    
    /**
     * @dev Claim staking rewards
     */
    function claimRewards() external {
        require(stakedAmount[msg.sender] > 0, "No staked tokens");
        _claimRewards();
    }
    
    /**
     * @dev Internal claim rewards
     */
    function _claimRewards() internal {
        uint256 staked = stakedAmount[msg.sender];
        if (staked == 0) return;
        
        // Simple reward calculation: 10% APY
        uint256 timeStaked = block.timestamp - lastStakeTime[msg.sender];
        uint256 rewards = (staked * 10 * timeStaked) / (365 days * 100);
        
        if (rewards > 0 && nodeRewards >= rewards) {
            _transfer(address(this), msg.sender, rewards);
            nodeRewards -= rewards;
            emit RewardsClaimed(msg.sender, rewards);
        }
        
        lastStakeTime[msg.sender] = block.timestamp;
    }
    
    /**
     * @dev Get staked balance
     */
    function getStakedBalance(address account) external view returns (uint256) {
        return stakedAmount[account];
    }
    
    /**
     * @dev Airdrop function
     */
    function airdrop(address[] calldata recipients, uint256[] calldata amounts) external onlyOwner {
        require(recipients.length == amounts.length, "Length mismatch");
        
        uint256 total;
        for (uint256 i = 0; i < amounts.length; i++) {
            total += amounts[i];
        }
        
        require(airdrop >= total, "Insufficient airdrop pool");
        
        for (uint256 i = 0; i < recipients.length; i++) {
            _transfer(address(this), recipients[i], amounts[i]);
            airdrop -= amounts[i];
        }
    }
}
