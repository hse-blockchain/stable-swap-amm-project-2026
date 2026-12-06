// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import {StarterAMM} from "../src/StarterAMM.sol";

contract Token is ERC20 {
    constructor() ERC20("Token", "T") {}

    function mint(address to, uint256 amount) external {
        _mint(to, amount);
    }
}

/// Делает то же, что сервер: кладёт резервы, вызывает initialize, даёт approve и свопает.
/// Копируйте под свой контракт.
contract StarterAMMTest is Test {
    uint256 constant RESERVE = 1_000_000e18;

    Token x;
    Token y;
    StarterAMM pool;
    address trader = makeAddr("trader");

    function setUp() public {
        x = new Token();
        y = new Token();
        pool = new StarterAMM();

        x.mint(address(pool), RESERVE);
        y.mint(address(pool), RESERVE);
        pool.initialize(address(x), address(y), RESERVE, RESERVE);

        x.mint(trader, RESERVE);
        y.mint(trader, RESERVE);
        vm.startPrank(trader);
        x.approve(address(pool), type(uint256).max);
        y.approve(address(pool), type(uint256).max);
        vm.stopPrank();
    }

    function test_SwapXForY() public {
        uint256 amountIn = 1000e18;

        vm.prank(trader);
        uint256 gasBefore = gasleft();
        uint256 amountOut = pool.swap(amountIn, true);
        uint256 gasUsed = gasBefore - gasleft();

        // Сервер проверяет то же самое после каждой сделки.
        assertEq(x.balanceOf(trader), RESERVE - amountIn);
        assertEq(y.balanceOf(trader), RESERVE + amountOut);
        assertLt(gasUsed, 2_000_000);
        assertGt(amountOut, 0);
    }
}
